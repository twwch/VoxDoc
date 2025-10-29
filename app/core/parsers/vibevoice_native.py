"""
VibeVoice TTS Native Integration
Direct integration with VibeVoice model without subprocess calls
"""

import time
import logging
from pathlib import Path
from typing import Dict, Optional, Any, List, Tuple
from datetime import datetime

import torch
from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import FileType

logger = logging.getLogger(__name__)


class VibeVoiceNativeParser(BaseParser):
    """
    VibeVoice TTS parser with native model integration
    
    This directly uses the VibeVoice model instead of calling external scripts
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize VibeVoice native parser"""
        super().__init__(config)
        
        # Model configuration
        self.model_path = config.get("model_path", "microsoft/VibeVoice-1.5B") if config else "microsoft/VibeVoice-1.5B"
        self.output_dir = Path(config.get("output_dir", "/tmp/vibevoice_output") if config else "/tmp/vibevoice_output")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Voice presets directory
        self.voices_dir = Path(config.get("voices_dir", "~/vibevoice_workspace/VibeVoice/demo/voices") if config else "~/vibevoice_workspace/VibeVoice/demo/voices").expanduser()
        
        # Device configuration
        self.device = self._get_device()
        self.dtype = self._get_dtype()
        self.attn_implementation = self._get_attention_implementation()
        
        # Model and processor (lazy loading)
        self.model = None
        self.processor = None
        self._model_loaded = False
        
        # Voice mapper
        self.voice_presets = {}
        self._setup_voice_presets()
        
        # Default speaker mappings based on available voices
        self.speaker_mappings = {
            "en": {
                0: "en-Frank_man",      # Male voice 1
                1: "en-Alice_woman",    # Female voice 1  
                2: "en-Carter_man",     # Male voice 2
                3: "en-Maya_woman"      # Female voice 2
            },
            "zh": {
                0: "zh-Bowen_man",      # Chinese male
                1: "zh-Xinran_woman",   # Chinese female
                2: "zh-Anchen_man_bgm", # Chinese male with BGM
                3: "zh-Xinran_woman"    # Reuse female voice
            },
            "in": {
                0: "in-Samuel_man",     # Indian English male
                1: "en-Alice_woman",    # Use English female
                2: "in-Samuel_man",     # Reuse
                3: "en-Maya_woman"      # Use English female
            }
        }
    
    def _get_device(self) -> str:
        """Determine the best device for inference"""
        if torch.cuda.is_available():
            return "cuda"
        elif torch.backends.mps.is_available():
            return "mps"
        else:
            return "cpu"
    
    def _get_dtype(self) -> torch.dtype:
        """Get appropriate dtype for the device"""
        if self.device == "cuda":
            return torch.bfloat16
        else:
            return torch.float32
    
    def _get_attention_implementation(self) -> str:
        """Get appropriate attention implementation"""
        if self.device == "cuda":
            return "flash_attention_2"
        else:
            return "sdpa"
    
    def _setup_voice_presets(self):
        """Setup voice presets by scanning the voices directory"""
        if not self.voices_dir.exists():
            logger.warning(f"Voices directory not found at {self.voices_dir}")
            # Use default voice paths
            self.voice_presets = {
                "Alice": "alice.wav",
                "Bob": "bob.wav", 
                "Charlie": "charlie.wav",
                "Diana": "diana.wav"
            }
            return
        
        # Scan for WAV files
        wav_files = list(self.voices_dir.glob("*.wav"))
        for wav_file in wav_files:
            name = wav_file.stem
            self.voice_presets[name] = str(wav_file)
            
            # Add variations of the name
            if '_' in name:
                short_name = name.split('_')[0]
                self.voice_presets[short_name] = str(wav_file)
            if '-' in name:
                short_name = name.split('-')[-1]
                self.voice_presets[short_name] = str(wav_file)
        
        logger.info(f"Found {len(self.voice_presets)} voice presets")
    
    def _load_model(self):
        """Load VibeVoice model and processor"""
        if self._model_loaded:
            return
        
        try:
            from vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference
            from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor
            
            logger.info(f"Loading VibeVoice model from {self.model_path}")
            logger.info(f"Device: {self.device}, dtype: {self.dtype}, attention: {self.attn_implementation}")
            
            # Load processor
            self.processor = VibeVoiceProcessor.from_pretrained(self.model_path)
            
            # Load model with device-specific configuration
            try:
                if self.device == "mps":
                    self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                        self.model_path,
                        torch_dtype=self.dtype,
                        attn_implementation=self.attn_implementation,
                        device_map=None
                    )
                    self.model.to("mps")
                elif self.device == "cuda":
                    self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                        self.model_path,
                        torch_dtype=self.dtype,
                        device_map="cuda",
                        attn_implementation=self.attn_implementation
                    )
                else:  # cpu
                    self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                        self.model_path,
                        torch_dtype=self.dtype,
                        device_map="cpu",
                        attn_implementation=self.attn_implementation
                    )
            except Exception as e:
                # Fallback to SDPA if flash_attention_2 fails
                if self.attn_implementation == "flash_attention_2":
                    logger.warning(f"Flash attention failed: {e}, falling back to SDPA")
                    self.attn_implementation = "sdpa"
                    self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                        self.model_path,
                        torch_dtype=self.dtype,
                        device_map=(self.device if self.device in ("cuda", "cpu") else None),
                        attn_implementation="sdpa"
                    )
                    if self.device == "mps":
                        self.model.to("mps")
                else:
                    raise
            
            self.model.eval()
            self.model.set_ddpm_inference_steps(num_steps=10)
            
            self._model_loaded = True
            logger.info("VibeVoice model loaded successfully")
            
        except ImportError as e:
            logger.error(f"VibeVoice not installed: {e}")
            logger.info("Please install VibeVoice from: https://github.com/microsoft/VibeVoice")
            raise
        except Exception as e:
            logger.error(f"Failed to load VibeVoice model: {e}")
            raise
    
    def is_available(self) -> bool:
        """Check if VibeVoice is available"""
        try:
            from vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference
            from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor
            import torch
            return True
        except ImportError:
            return False
    
    def supports_file(self, file_path: Path) -> bool:
        """VibeVoice doesn't support file input - it generates audio"""
        return False
    
    def _get_voice_path(self, speaker_name: str) -> str:
        """Get voice file path for a speaker"""
        # Try exact match
        if speaker_name in self.voice_presets:
            return self.voice_presets[speaker_name]
        
        # Try case-insensitive match
        speaker_lower = speaker_name.lower()
        for name, path in self.voice_presets.items():
            if name.lower() == speaker_lower:
                return path
        
        # Try partial match
        for name, path in self.voice_presets.items():
            if name.lower() in speaker_lower or speaker_lower in name.lower():
                return path
        
        # Default to first available voice
        if self.voice_presets:
            default = list(self.voice_presets.values())[0]
            logger.warning(f"No voice found for '{speaker_name}', using default")
            return default
        
        # No voices available
        logger.warning(f"No voice presets available")
        return None
    
    def _format_script(self, text: str, speaker_id: int, language: str) -> Tuple[str, List[str]]:
        """
        Format text for VibeVoice processing
        
        Returns: (formatted_script, voice_samples)
        """
        # Normalize language code
        lang_code = language.lower()
        if lang_code not in self.speaker_mappings:
            lang_code = "en"  # Default to English
        
        # Get the appropriate voice for this speaker and language
        speaker_id = min(max(speaker_id, 0), 3)  # Ensure 0-3 range
        voice_name = self.speaker_mappings[lang_code].get(speaker_id, 
                                                          self.speaker_mappings[lang_code][0])
        
        # Format script - VibeVoice expects "Speaker X: text" format
        # Using Speaker 1 for single speaker generation
        script = f"Speaker 1: {text}"
        
        # Get voice sample path
        voice_path = self._get_voice_path(voice_name)
        voice_samples = [voice_path] if voice_path else []
        
        logger.info(f"Using voice: {voice_name} for speaker_id: {speaker_id}, language: {language}")
        
        return script, voice_samples
    
    async def generate_speech(
        self,
        text: str,
        speaker_id: int = 0,
        language: str = "en",
        temperature: float = 0.7,
        speed: float = 1.0,
        output_format: str = "wav",
        cfg_scale: float = 1.3
    ) -> Dict[str, Any]:
        """
        Generate speech using native VibeVoice model
        
        Args:
            text: Text to convert to speech
            speaker_id: Speaker ID (0-3)
            language: Language ("en" or "zh")
            temperature: Generation temperature (not used in VibeVoice)
            speed: Speech speed multiplier (not directly supported)
            output_format: Output format (wav)
            cfg_scale: Classifier-Free Guidance scale
            
        Returns:
            Dict with file path and metadata
        """
        
        # Load model if not loaded
        self._load_model()
        
        # Format script and get voice samples
        script, voice_samples = self._format_script(text, speaker_id, language)
        
        # If no voice samples available, create a dummy one
        if not voice_samples:
            logger.warning("No voice samples available, using text-only generation")
            voice_samples = [""]  # Empty path will be handled by processor
        
        logger.info(f"Generating speech for: {text[:50]}...")
        logger.info(f"Speaker: {speaker_id}, Language: {language}")
        
        # Prepare inputs
        inputs = self.processor(
            text=[script],  # Batch of 1
            voice_samples=[voice_samples],  # Batch of 1
            padding=True,
            return_tensors="pt",
            return_attention_mask=True
        )
        
        # Move to device
        for k, v in inputs.items():
            if torch.is_tensor(v):
                inputs[k] = v.to(self.device)
        
        # Generate audio
        start_time = time.time()
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=None,
                cfg_scale=cfg_scale,
                tokenizer=self.processor.tokenizer,
                generation_config={'do_sample': False},
                verbose=False
            )
        
        generation_time = time.time() - start_time
        
        # Calculate metrics
        sample_rate = 24000  # VibeVoice uses 24kHz
        if outputs.speech_outputs and outputs.speech_outputs[0] is not None:
            audio_samples = outputs.speech_outputs[0].shape[-1] if len(outputs.speech_outputs[0].shape) > 0 else len(outputs.speech_outputs[0])
            audio_duration = audio_samples / sample_rate
        else:
            raise RuntimeError("No audio output generated")
        
        # Save audio file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"speech_{speaker_id}_{language}_{timestamp}.{output_format}"
        output_path = self.output_dir / filename
        
        # Save using processor
        self.processor.save_audio(
            outputs.speech_outputs[0],  # First batch item
            output_path=str(output_path)
        )
        
        file_size = output_path.stat().st_size
        
        logger.info(f"Generated {audio_duration:.2f}s audio in {generation_time:.2f}s")
        logger.info(f"RTF: {generation_time/audio_duration:.2f}x, saved to: {output_path}")
        
        # Get speaker name from mappings
        lang_code = language.lower()
        if lang_code not in self.speaker_mappings:
            lang_code = "en"
        speaker_id_clamped = min(max(speaker_id, 0), 3)
        voice_name = self.speaker_mappings[lang_code].get(speaker_id_clamped, 
                                                          self.speaker_mappings[lang_code][0])
        
        return {
            "file_path": str(output_path),
            "filename": filename,
            "sample_rate": sample_rate,
            "duration": audio_duration,
            "format": output_format,
            "file_size": file_size,
            "speaker_id": speaker_id,
            "speaker_name": voice_name.split('_')[0].split('-')[-1],  # Extract just the name part
            "language": language,
            "text_length": len(text),
            "generation_time": generation_time,
            "rtf": generation_time / audio_duration,
            "model": self.model_path,
            "device": self.device
        }
    
    async def generate_speech_binary(
        self,
        text: str,
        speaker_id: int = 0,
        language: str = "en",
        temperature: float = 0.7,
        speed: float = 1.0,
        output_format: str = "wav",
        cfg_scale: float = 1.3
    ) -> Dict[str, Any]:
        """Generate speech and return as binary data"""
        
        # Generate speech file
        result = await self.generate_speech(
            text=text,
            speaker_id=speaker_id,
            language=language,
            temperature=temperature,
            speed=speed,
            output_format=output_format,
            cfg_scale=cfg_scale
        )
        
        # Read file as binary
        file_path = Path(result["file_path"])
        with open(file_path, "rb") as f:
            audio_data = f.read()
        
        # Optionally delete the file
        try:
            file_path.unlink()
        except Exception as e:
            logger.warning(f"Could not delete temp file: {e}")
        
        # Update result
        result["audio_data"] = audio_data
        del result["file_path"]
        
        return result
    
    async def parse(self, file_path: Optional[Path], parse_method: Any, **kwargs) -> None:
        """Not used for TTS"""
        raise NotImplementedError(
            "VibeVoice is a TTS generator. Use generate_speech() instead."
        )
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return parser capabilities"""
        return ParserCapabilities(
            supports_ocr=False,
            supports_tables=False,
            supports_images=False,
            supports_formulas=False,
            supports_metadata=True,
            supported_formats=[FileType.AUDIO],
            max_file_size=0,
            requires_gpu=False
        )
    
    def __str__(self) -> str:
        """String representation"""
        return "VibeVoiceNative"