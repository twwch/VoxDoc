"""WhisperASR parser implementation - fallback for WhisperX audio/video transcription"""

import json
import logging
import tempfile
import shutil
import subprocess
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional, List
import mimetypes

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, DocumentMetadata, PageContent,
    SpeakerSegment, FileType
)
from app.models.request import ParseMethod

logger = logging.getLogger(__name__)


class WhisperASRParser(BaseParser):
    """WhisperASR-based audio/video transcription parser (fallback for WhisperX)"""
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize WhisperASR parser"""
        super().__init__(config)
        
        # Extract whisperasr config if nested
        if config and "whisperasr" in config:
            whisperasr_config = config["whisperasr"]
        else:
            whisperasr_config = config or {}
        
        self.model_name = whisperasr_config.get("model", "base")
        self.language = whisperasr_config.get("language", "auto")
        self.device = whisperasr_config.get("device", "cpu")
        self.compute_type = whisperasr_config.get("compute_type", "int8")
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return WhisperASR capabilities"""
        return ParserCapabilities(
            supports_ocr=False,
            supports_tables=False,
            supports_images=False,
            supports_formulas=False,
            supports_metadata=True,
            supported_formats=[
                FileType.AUDIO, FileType.VIDEO,
                FileType.MP3, FileType.WAV, 
                FileType.MP4, FileType.AVI, FileType.MKV
            ],
            max_file_size=524288000,  # 500MB
            requires_gpu=False  # Can use GPU but not required
        )
    
    def is_available(self) -> bool:
        """Check if WhisperASR is available"""
        try:
            # Check if ffmpeg is available
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                logger.warning("ffmpeg is not available")
                return False
            
            # Try to import whisper (OpenAI Whisper)
            try:
                import whisper
                logger.info("WhisperASR (OpenAI Whisper) is available")
                return True
            except ImportError:
                logger.warning("OpenAI Whisper is not installed")
                return False
                
        except Exception as e:
            logger.warning(f"WhisperASR not available: {e}")
            return False
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse audio/video file using WhisperASR
        
        Args:
            file_path: Path to audio/video file
            parse_method: Parsing method (not used for audio/video)
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Transcribed document
        """
        if not self.is_available():
            raise ImportError("WhisperASR (OpenAI Whisper) is not installed or ffmpeg is missing")
        
        # Create temporary output directory
        temp_dir = tempfile.mkdtemp(prefix="whisperasr_")
        output_dir = Path(temp_dir)
        
        try:
            logger.info(f"Transcribing {file_path} with WhisperASR")
            
            # Get file metadata
            metadata = await self._extract_metadata(file_path)
            
            # Convert video to audio if needed
            audio_path = await self._extract_audio(file_path, output_dir)
            
            # Process with OpenAI Whisper
            result = await self._process_with_whisper(audio_path)
            metadata.parser_used = "WhisperASR (OpenAI Whisper)"
            
            # Create document
            document = self._create_document(
                metadata,
                result["segments"],
                result["text"],
                file_path
            )
            
            return await self.postprocess(document)
            
        except Exception as e:
            logger.error(f"WhisperASR transcription failed: {str(e)}")
            raise
        finally:
            # Cleanup temporary directory
            if output_dir.exists():
                try:
                    shutil.rmtree(output_dir)
                except Exception as e:
                    logger.warning(f"Failed to cleanup temp directory: {e}")
    
    async def _process_with_whisper(self, audio_path: Path) -> Dict[str, Any]:
        """Process audio with OpenAI Whisper for transcription"""
        import whisper
        
        logger.info("Using OpenAI Whisper for transcription")
        
        # Load model
        model = whisper.load_model(self.model_name)
        
        # Transcribe
        result = await asyncio.to_thread(
            model.transcribe,
            str(audio_path),
            language=self.language if self.language != "auto" else None,
            verbose=False
        )
        
        # Convert to our format (no speaker info in basic Whisper)
        segments = []
        for seg in result.get("segments", []):
            segments.append(SpeakerSegment(
                speaker_id="SPEAKER_00",
                speaker_label="Speaker",
                start_time=seg["start"],
                end_time=seg["end"],
                text=seg["text"].strip()
            ))
        
        return {
            "segments": segments,
            "text": result.get("text", ""),
            "language": result.get("language", "unknown")
        }
    
    async def _extract_metadata(self, file_path: Path) -> DocumentMetadata:
        """Extract metadata from audio/video file"""
        metadata = DocumentMetadata(
            file_type=self._get_file_type(file_path),
            file_size=file_path.stat().st_size if file_path.exists() else None,
            parser_used="WhisperASR"
        )
        
        try:
            # Use ffprobe to get media info
            result = await asyncio.create_subprocess_exec(
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                str(file_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await result.communicate()
            
            if stdout:
                info = json.loads(stdout)
                format_info = info.get("format", {})
                
                # Extract duration
                duration = format_info.get("duration")
                if duration:
                    metadata.duration = float(duration)
                
                # Extract title from tags
                tags = format_info.get("tags", {})
                metadata.title = tags.get("title") or file_path.stem
                metadata.author = tags.get("artist") or tags.get("author")
                
                # Extract audio stream info
                streams = info.get("streams", [])
                for stream in streams:
                    if stream.get("codec_type") == "audio":
                        # Convert string values to int if needed
                        sample_rate = stream.get("sample_rate")
                        if sample_rate:
                            metadata.sample_rate = int(sample_rate) if isinstance(sample_rate, str) else sample_rate
                        channels = stream.get("channels")
                        if channels:
                            metadata.channels = int(channels) if isinstance(channels, str) else channels
                        metadata.codec = stream.get("codec_name")
                        break
        except Exception as e:
            logger.warning(f"Failed to extract metadata with ffprobe: {e}")
            metadata.title = file_path.stem
        
        return metadata
    
    async def _extract_audio(self, file_path: Path, output_dir: Path) -> Path:
        """Extract audio from video file or copy audio file"""
        output_path = output_dir / "audio.wav"
        
        # Check if it's already an audio file
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type and mime_type.startswith("audio/"):
            # For audio files, convert to WAV for better compatibility
            cmd = [
                "ffmpeg", "-i", str(file_path),
                "-ar", "16000",  # 16kHz sample rate
                "-ac", "1",  # Mono
                "-y",  # Overwrite
                str(output_path)
            ]
        else:
            # Extract audio from video
            cmd = [
                "ffmpeg", "-i", str(file_path),
                "-vn",  # No video
                "-ar", "16000",  # 16kHz sample rate
                "-ac", "1",  # Mono
                "-y",  # Overwrite
                str(output_path)
            ]
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        _, stderr = await process.communicate()
        
        if process.returncode != 0:
            raise RuntimeError(f"Failed to extract audio: {stderr.decode()}")
        
        return output_path
    
    def _get_file_type(self, file_path: Path) -> FileType:
        """Determine file type from extension"""
        ext = file_path.suffix.lower()
        
        audio_extensions = {'.mp3', '.wav', '.m4a', '.flac', '.ogg', '.wma', '.aac'}
        video_extensions = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'}
        
        if ext in audio_extensions:
            return FileType.AUDIO
        elif ext in video_extensions:
            return FileType.VIDEO
        elif ext == '.mp3':
            return FileType.MP3
        elif ext == '.wav':
            return FileType.WAV
        elif ext == '.mp4':
            return FileType.MP4
        elif ext == '.avi':
            return FileType.AVI
        elif ext == '.mkv':
            return FileType.MKV
        else:
            return FileType.UNKNOWN
    
    def _create_document(
        self,
        metadata: DocumentMetadata,
        segments: List[SpeakerSegment],
        full_text: str,
        file_path: Path
    ) -> ParsedDocument:
        """Create ParsedDocument from transcription results"""
        
        # Count unique speakers
        unique_speakers = set(seg.speaker_id for seg in segments)
        metadata.num_speakers = len(unique_speakers)
        
        # Generate formatted transcript with timestamps
        formatted_transcript_lines = []
        for segment in segments:
            # Format timestamp
            start_min = int(segment.start_time // 60)
            start_sec = segment.start_time % 60
            end_min = int(segment.end_time // 60)
            end_sec = segment.end_time % 60
            
            # Add formatted line
            formatted_transcript_lines.append(
                f"[{start_min:02d}:{start_sec:05.2f} - {end_min:02d}:{end_sec:05.2f}]\n{segment.text}"
            )
        
        formatted_transcript = "\n\n".join(formatted_transcript_lines)
        
        # Create single page with all content
        page = PageContent(
            page_number=1,
            raw_text=full_text,
            transcript=formatted_transcript,  # Use formatted transcript
            speaker_segments=segments,
            duration=metadata.duration
        )
        
        # Generate markdown content with timestamps
        markdown_lines = [f"# Transcription: {metadata.title or file_path.stem}\n"]
        
        if metadata.duration:
            minutes = int(metadata.duration // 60)
            seconds = int(metadata.duration % 60)
            markdown_lines.append(f"**Duration:** {minutes}:{seconds:02d}\n")
        
        markdown_lines.append("\n---\n\n")
        
        # Add transcription with timestamps
        for segment in segments:
            # Format timestamp
            start_min = int(segment.start_time // 60)
            start_sec = segment.start_time % 60
            markdown_lines.append(f"[{start_min:02d}:{start_sec:05.2f}] {segment.text}\n")
        
        page.markdown_content = "\n".join(markdown_lines)
        
        # Calculate word count
        page.calculate_counts()
        
        # Update metadata
        metadata.total_words = page.word_count
        metadata.total_characters = page.character_count
        metadata.total_pages = 1  # Always 1 page for audio/video
        
        # Create document
        document = ParsedDocument(
            document_metadata=metadata,
            pages=[page],
            markdown_content=page.markdown_content
        )
        
        return document