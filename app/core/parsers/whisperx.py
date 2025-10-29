"""WhisperX parser implementation for audio/video transcription with speaker diarization"""

import json
import logging
import tempfile
import shutil
import subprocess
import asyncio
import os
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


class WhisperXParser(BaseParser):
    """WhisperX-based audio/video transcription parser with speaker diarization"""
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize WhisperX parser"""
        super().__init__(config)
        
        # Extract whisperx config if nested
        if config and "whisperx" in config:
            whisperx_config = config["whisperx"]
        else:
            whisperx_config = config or {}
        
        self.model_name = whisperx_config.get("model", "base")
        self.language = whisperx_config.get("language", "auto")
        # Force CPU on macOS since WhisperX doesn't support MPS
        self.device = whisperx_config.get("device", "cpu")
        if self.device == "mps":
            logger.info("MPS device not supported by WhisperX, using CPU instead")
            self.device = "cpu"
        self.compute_type = whisperx_config.get("compute_type", "int8")
        self.hf_token = whisperx_config.get("hf_token") or os.environ.get("HF_TOKEN")
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return WhisperX capabilities"""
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
        """Check if WhisperX is available"""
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
            
            # Try WhisperX first
            try:
                import whisperx
                logger.info("WhisperX is available")
                return True
            except ImportError:
                # Fall back to OpenAI Whisper
                import whisper
                logger.info("Using OpenAI Whisper (WhisperX not available)")
                return True
                
        except Exception as e:
            logger.warning(f"Audio/video parser not available: {e}")
            return False
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse audio/video file using WhisperX
        
        Args:
            file_path: Path to audio/video file
            parse_method: Parsing method (not used for audio/video)
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Transcribed document with speaker diarization
        """
        if not self.is_available():
            raise ImportError("WhisperX/Whisper is not installed or ffmpeg is missing")
        
        # Create temporary output directory
        temp_dir = tempfile.mkdtemp(prefix="whisperx_")
        output_dir = Path(temp_dir)
        
        try:
            logger.info(f"Transcribing {file_path} with WhisperX")
            
            # Get file metadata
            metadata = await self._extract_metadata(file_path)
            
            # Convert video to audio if needed
            audio_path = await self._extract_audio(file_path, output_dir)
            
            # Try WhisperX first, fall back to Whisper
            try:
                import whisperx
                result = await self._process_with_whisperx(
                    audio_path, 
                    include_speakers=kwargs.get("include_speakers", True),
                    **kwargs
                )
                metadata.parser_used = "WhisperX"
            except ImportError:
                logger.info("WhisperX not available, using OpenAI Whisper")
                result = await self._process_with_whisper(audio_path)
                metadata.parser_used = "OpenAI Whisper"
            
            # Create document
            document = self._create_document(
                metadata,
                result["segments"],
                result["text"],
                file_path
            )
            
            return await self.postprocess(document)
            
        except Exception as e:
            logger.error(f"Transcription failed: {str(e)}")
            raise
        finally:
            # Cleanup temporary directory
            if output_dir.exists():
                try:
                    shutil.rmtree(output_dir)
                except Exception as e:
                    logger.warning(f"Failed to cleanup temp directory: {e}")
    
    async def _process_with_whisperx(
        self,
        audio_path: Path,
        include_speakers: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """Process audio with WhisperX for transcription and diarization"""
        import whisperx
        import torch
        
        # Determine device and compute type
        # Note: WhisperX doesn't support MPS device, so we skip it
        if torch.cuda.is_available():
            device = "cuda"
            compute_type = "float16"
        else:
            device = "cpu"
            compute_type = "int8"
        
        logger.info(f"Using device: {device}, compute_type: {compute_type}")
        
        # Load model
        model = whisperx.load_model(
            self.model_name,
            device,
            compute_type=compute_type,
            language=self.language if self.language != "auto" else None
        )
        
        # Load audio
        audio = whisperx.load_audio(str(audio_path))
        
        # Transcribe
        logger.info("Transcribing audio...")
        result = model.transcribe(
            audio,
            batch_size=16,
            language=self.language if self.language != "auto" else None
        )
        
        # Get detected language
        detected_language = result.get("language", "en")
        logger.info(f"Detected language: {detected_language}")
        
        # Align timestamps for better accuracy
        logger.info("Aligning timestamps...")
        model_a, metadata_a = whisperx.load_align_model(
            language_code=detected_language,
            device=device
        )
        result = whisperx.align(
            result["segments"],
            model_a,
            metadata_a,
            audio,
            device,
            return_char_alignments=False
        )
        
        # Speaker diarization if requested and HF token available
        if include_speakers and self.hf_token:
            try:
                logger.info("Performing speaker diarization...")
                import whisperx.diarize
                diarize_model = whisperx.diarize.DiarizationPipeline(
                    use_auth_token=self.hf_token,
                    device=device
                )

                
                # Get minimum and maximum number of speakers if known
                min_speakers = kwargs.get("min_speakers", None)
                max_speakers = kwargs.get("max_speakers", None)
                
                diarize_segments = diarize_model(
                    audio,
                    min_speakers=min_speakers,
                    max_speakers=max_speakers
                )
                
                # Assign speakers to word segments
                result = whisperx.assign_word_speakers(
                    diarize_segments,
                    result
                )
                logger.info("Speaker diarization completed")
            except Exception as e:
                logger.warning(f"Speaker diarization failed: {e}")
                logger.info("Continuing without speaker labels")
        elif include_speakers and not self.hf_token:
            logger.warning("HF_TOKEN not set, skipping speaker diarization")
        
        # Convert to our format with speaker renumbering based on appearance order
        segments = []
        speaker_mapping = {}  # Map original speaker IDs to new numbered labels
        speaker_counter = 1
        
        for seg in result["segments"]:
            # Get speaker info if available
            speaker_id = seg.get("speaker", "SPEAKER_00")
            
            # Create consistent speaker labels based on order of appearance
            if speaker_id not in speaker_mapping:
                if speaker_id.startswith("SPEAKER_"):
                    speaker_mapping[speaker_id] = f"Speaker {speaker_counter}"
                    speaker_counter += 1
                else:
                    speaker_mapping[speaker_id] = speaker_id
            
            speaker_label = speaker_mapping[speaker_id]
            
            segments.append(SpeakerSegment(
                speaker_id=speaker_id,
                speaker_label=speaker_label,
                start_time=seg["start"],
                end_time=seg["end"],
                text=seg["text"].strip(),
                confidence=seg.get("confidence")
            ))
        
        # Get full text
        full_text = " ".join(seg["text"].strip() for seg in result["segments"])
        
        return {
            "segments": segments,
            "text": full_text,
            "language": detected_language
        }
    
    async def _process_with_whisper(self, audio_path: Path) -> Dict[str, Any]:
        """Fallback to basic Whisper if WhisperX is not available"""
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
        
        # Convert to our format (no speaker info)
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
            parser_used="WhisperX"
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
        
        # Generate formatted transcript with speaker labels and timestamps
        formatted_transcript_lines = []
        for segment in segments:
            # Format timestamp
            start_min = int(segment.start_time // 60)
            start_sec = segment.start_time % 60
            end_min = int(segment.end_time // 60)
            end_sec = segment.end_time % 60
            
            # Add formatted line
            formatted_transcript_lines.append(
                f"{segment.speaker_label} [{start_min:02d}:{start_sec:05.2f} - {end_min:02d}:{end_sec:05.2f}]\n{segment.text}"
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
        
        # Generate markdown content with speaker segments
        markdown_lines = [f"# Transcription: {metadata.title or file_path.stem}\n"]
        
        if metadata.duration:
            minutes = int(metadata.duration // 60)
            seconds = int(metadata.duration % 60)
            markdown_lines.append(f"**Duration:** {minutes}:{seconds:02d}\n")
        
        if metadata.num_speakers and metadata.num_speakers > 1:
            markdown_lines.append(f"**Speakers:** {metadata.num_speakers}\n")
        
        markdown_lines.append("\n---\n")
        
        # Add speaker segments
        current_speaker = None
        for segment in segments:
            if segment.speaker_id != current_speaker:
                markdown_lines.append(f"\n**{segment.speaker_label}:**\n")
                current_speaker = segment.speaker_id
            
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