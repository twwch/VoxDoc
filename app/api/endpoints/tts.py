"""TTS (Text-to-Speech) API endpoints"""

import logging
import base64
from typing import Optional
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from app.core.parsers.factory import ParserFactory
from app.models.request import ParserType
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()


class TTSRequest(BaseModel):
    """TTS generation request model"""
    text: str = Field(..., description="Text to convert to speech", max_length=10000)
    speaker_id: int = Field(0, ge=0, le=3, description="Speaker ID (0-3)")
    language: str = Field("en", pattern="^(en|zh|in)$", description="Language: 'en' (English), 'zh' (Chinese), 'in' (Indian English)")
    output_format: str = Field("wav", pattern="^(wav|mp3)$", description="Output format: 'wav' or 'mp3'")
    speed: float = Field(1.0, gt=0.5, le=2.0, description="Speech speed (0.5-2.0)")
    temperature: float = Field(0.7, ge=0.1, le=1.0, description="Generation temperature (0.1-1.0)")
    cfg_scale: float = Field(1.3, ge=0.5, le=3.0, description="CFG scale for generation (0.5-3.0)")
    return_base64: bool = Field(False, description="Return audio as base64 string instead of binary")


class TTSResponse(BaseModel):
    """TTS generation response model"""
    audio_data: Optional[str] = Field(None, description="Base64 encoded audio data (if return_base64=True)")
    duration: float = Field(..., description="Audio duration in seconds")
    sample_rate: int = Field(..., description="Audio sample rate")
    format: str = Field(..., description="Audio format")
    text_length: int = Field(..., description="Input text length")
    speaker_id: int = Field(..., description="Speaker ID used")
    language: str = Field(..., description="Language used")


@router.post("/generate", response_model=TTSResponse, responses={
    200: {"description": "Audio generated successfully"},
    400: {"description": "Invalid request parameters"},
    500: {"description": "TTS generation failed"}
})
async def generate_speech(request: TTSRequest, response: Response):
    """
    Generate speech from text using VibeVoice-1.5B
    
    This endpoint converts text to speech using Microsoft's VibeVoice model.
    Supports multiple speakers, languages (English/Chinese), and output formats.
    
    Args:
        request: TTS request parameters
        response: FastAPI response object for setting headers
        
    Returns:
        Audio data (binary or base64) with metadata
    """
    try:
        # Get settings and config
        settings = get_settings()
        config = settings.to_service_config()
        parser_config = config.get("parser_config", {})
        
        # Get VibeVoice parser
        parser = ParserFactory.get_parser(ParserType.VIBEVOICE, parser_config)
        
        if not parser.is_available():
            raise HTTPException(
                status_code=500,
                detail="VibeVoice TTS is not available. Please install required dependencies."
            )
        
        logger.info(f"Generating speech for {len(request.text)} characters")
        
        # Generate speech - use binary method for direct return
        result = await parser.generate_speech_binary(
            text=request.text,
            speaker_id=request.speaker_id,
            language=request.language,
            temperature=request.temperature,
            speed=request.speed,
            output_format=request.output_format,
            cfg_scale=request.cfg_scale
        )
        
        # Prepare response
        if request.return_base64:
            # Return as JSON with base64 audio
            audio_b64 = base64.b64encode(result["audio_data"]).decode("utf-8")
            return TTSResponse(
                audio_data=audio_b64,
                duration=result["duration"],
                sample_rate=result["sample_rate"],
                format=result["format"],
                text_length=result["text_length"],
                speaker_id=result["speaker_id"],
                language=result["language"]
            )
        else:
            # Return binary audio with appropriate headers
            content_type = f"audio/{request.output_format}"
            response.headers["Content-Type"] = content_type
            response.headers["Content-Disposition"] = f'attachment; filename="speech.{request.output_format}"'
            
            # Add metadata in custom headers
            response.headers["X-Audio-Duration"] = str(result["duration"])
            response.headers["X-Audio-Sample-Rate"] = str(result["sample_rate"])
            response.headers["X-Audio-Speaker-Id"] = str(result["speaker_id"])
            response.headers["X-Audio-Language"] = result["language"]
            
            return Response(
                content=result["audio_data"],
                media_type=content_type,
                headers=response.headers
            )
    
    except ValueError as e:
        logger.error(f"Invalid request: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"TTS generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")


@router.get("/speakers", response_model=dict)
async def get_speakers():
    """
    Get available speakers and their descriptions
    
    Returns:
        Dict of speaker IDs and descriptions
    """
    return {
        "speakers": {
            "en": [
                {"id": 0, "name": "Frank", "description": "English male voice 1"},
                {"id": 1, "name": "Alice", "description": "English female voice 1"},
                {"id": 2, "name": "Carter", "description": "English male voice 2"},
                {"id": 3, "name": "Maya", "description": "English female voice 2"}
            ],
            "zh": [
                {"id": 0, "name": "Bowen", "description": "Chinese male voice"},
                {"id": 1, "name": "Xinran", "description": "Chinese female voice"},
                {"id": 2, "name": "Anchen", "description": "Chinese male voice with BGM"},
                {"id": 3, "name": "Xinran", "description": "Chinese female voice"}
            ],
            "in": [
                {"id": 0, "name": "Samuel", "description": "Indian English male voice"},
                {"id": 1, "name": "Alice", "description": "English female voice"},
                {"id": 2, "name": "Samuel", "description": "Indian English male voice"},
                {"id": 3, "name": "Maya", "description": "English female voice"}
            ]
        },
        "total": 4,
        "note": "Speaker selection depends on language. Different voices for different languages."
    }


@router.get("/languages", response_model=dict)
async def get_languages():
    """
    Get supported languages
    
    Returns:
        Dict of supported languages
    """
    return {
        "languages": [
            {"code": "en", "name": "English", "native": "English", "voices": 4},
            {"code": "zh", "name": "Chinese", "native": "中文", "voices": 3},
            {"code": "in", "name": "Indian English", "native": "Indian English", "voices": 1}
        ],
        "total": 3,
        "note": "Different languages have different voice options available"
    }


@router.get("/status", response_model=dict)
async def get_tts_status():
    """
    Check TTS service status
    
    Returns:
        Dict with service status information
    """
    try:
        # Get settings and config
        settings = get_settings()
        config = settings.to_service_config()
        parser_config = config.get("parser_config", {})
        
        # Check VibeVoice availability
        parser = ParserFactory.get_parser(ParserType.VIBEVOICE, parser_config)
        is_available = parser.is_available()
        
        return {
            "service": "VibeVoice TTS",
            "version": "1.5B",
            "available": is_available,
            "model": "microsoft/VibeVoice-1.5B",
            "max_text_length": 10000,
            "max_duration": "90 minutes",
            "supported_formats": ["wav", "mp3"],
            "gpu_available": "cuda" if is_available else "cpu"
        }
    except Exception as e:
        return {
            "service": "VibeVoice TTS",
            "available": False,
            "error": str(e)
        }