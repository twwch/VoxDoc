"""Request models for API endpoints"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class ParserType(str, Enum):
    """Available parser types"""
    AUTO = "auto"
    MINERU = "mineru"
    PYPDF = "pypdf"
    WHISPERX = "whisperx"
    WHISPERASR = "whisperasr"
    DOCX = "docx"
    PPTX = "pptx"
    EXCEL = "excel"
    CRAWL4AI = "crawl4ai"
    TEXTIN = "textin"
    PLAINTEXT = "plaintext"
    VIBEVOICE = "vibevoice"


class ParseMethod(str, Enum):
    """Parse methods for specific parsers"""
    AUTO = "auto"
    OCR = "ocr"
    TEXT = "text"
    HYBRID = "hybrid"


class ParseRequest(BaseModel):
    """Document parse request model"""
    url: HttpUrl = Field(..., description="File download URL")
    parser_type: Optional[ParserType] = Field(
        ParserType.AUTO,
        description="Parser to use (auto will select best parser)"
    )
    parse_method: Optional[ParseMethod] = Field(
        ParseMethod.AUTO,
        description="Parse method: auto, ocr, text, hybrid"
    )
    include_images: Optional[bool] = Field(
        True,
        description="Include images in result"
    )
    include_tables: Optional[bool] = Field(
        True,
        description="Include tables in result"
    )
    include_metadata: Optional[bool] = Field(
        True,
        description="Include document metadata"
    )
    # Audio/Video specific options
    include_speakers: Optional[bool] = Field(
        True,
        description="Include speaker diarization for audio/video (if available)"
    )
    whisper_model: Optional[str] = Field(
        "base",
        description="Whisper model to use: tiny, base, small, medium, large"
    )
    language: Optional[str] = Field(
        "auto",
        description="Language code for transcription (e.g., 'en', 'zh', 'auto')"
    )
    max_pages: Optional[int] = Field(
        None,
        description="Maximum number of pages to parse"
    )
    timeout: Optional[int] = Field(
        300,
        description="Parse timeout in seconds"
    )
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "url": "https://example.com/document.pdf",
                "parser_type": "auto",
                "parse_method": "auto",
                "include_images": True,
                "include_tables": True,
                "include_metadata": True,
                "max_pages": None,
                "timeout": 300
            }
        }
    }