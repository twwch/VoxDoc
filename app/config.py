"""Application configuration"""

from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = Field(default="Document Parser Service")
    VERSION: str = Field(default="1.0.0")
    DEBUG: bool = Field(default=False)
    
    # API
    API_HOST: str = Field(default="0.0.0.0")
    API_PORT: int = Field(default=8000)
    API_PREFIX: str = Field(default="/api/docs/v1")
    WORKERS: int = Field(default=4)
    
    # CORS
    CORS_ORIGINS: str = Field(default="*")
    ALLOWED_ORIGINS: str = Field(default="*")
    
    # Parser
    TEMP_DIR: str = Field(default="/tmp/parser", alias="PARSER_TEMP_DIR")
    MAX_FILE_SIZE: int = Field(default=104857600)  # 100MB
    DOWNLOAD_TIMEOUT: int = Field(default=60)
    PARSE_TIMEOUT: int = Field(default=300)
    CLEANUP_DELAY: int = Field(default=60, alias="CLEANUP_AFTER_SECONDS")  # 60s default, 0 for immediate cleanup
    
    # MinerU specific
    MINERU_MODEL_PATH: Optional[str] = Field(default=None, alias="MODEL_PATH")
    MINERU_PARSE_METHOD: str = Field(default="auto", alias="PARSE_METHOD")
    
    # Whisper/Audio specific
    HF_TOKEN: Optional[str] = Field(default=None)
    WHISPER_MODEL: str = Field(default="base")
    WHISPER_DEVICE: str = Field(default="cpu")
    
    # WhisperASR specific (fallback for WhisperX)
    WHISPERASR_MODEL: str = Field(default="base", alias="WHISPERASR_MODEL")
    WHISPERASR_DEVICE: str = Field(default="cpu", alias="WHISPERASR_DEVICE")
    WHISPERASR_LANGUAGE: str = Field(default="auto", alias="WHISPERASR_LANGUAGE")
    
    # Logging
    LOG_LEVEL: str = Field(default="INFO")
    LOG_FILE: Optional[str] = Field(default=None)
    
    # Security
    API_KEY: Optional[str] = Field(default=None)
    RATE_LIMIT: int = Field(default=100)
    
    # API Documentation Authentication
    DOCS_USERNAME: str = Field(default="iweaver", alias="DOCS_USERNAME")
    DOCS_PASSWORD: str = Field(default="iweaverG5Tr#@2015", alias="DOCS_PASSWORD")
    
    # TextIn (合合信息) API
    TEXTIN_APP_ID: Optional[str] = Field(default=None)
    TEXTIN_SECRET_CODE: Optional[str] = Field(default=None)
    
    # Supported file types configuration
    SUPPORTED_EXTENSIONS: str = Field(
        default=".pdf,.doc,.docx,.xls,.xlsx,.csv,.ppt,.pptx,.png,.jpg,.jpeg,.mp3,.wav,.m4a,.mp4,.avi,.mkv,.mov,.html,.htm",
        description="Comma-separated list of supported file extensions"
    )
    
    # Model paths (for Whisper/HuggingFace)
    TORCH_HOME: Optional[str] = Field(default=None)
    HF_HOME: Optional[str] = Field(default=None)
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "env_file_encoding": "utf-8"
    }
    
    def to_service_config(self):
        """Convert to dict for passing to services"""
        return {
            "temp_dir": self.TEMP_DIR,
            "max_file_size": self.MAX_FILE_SIZE,
            "timeout": self.DOWNLOAD_TIMEOUT,
            "cleanup_delay": self.CLEANUP_DELAY,
            "parser_config": {
                "mineru": {
                    "model_path": self.MINERU_MODEL_PATH,
                    "parse_method": self.MINERU_PARSE_METHOD,
                    "max_file_size": self.MAX_FILE_SIZE
                },
                "whisperx": {
                    "hf_token": self.HF_TOKEN,
                    "model": self.WHISPER_MODEL,
                    "device": self.WHISPER_DEVICE,
                    "max_file_size": self.MAX_FILE_SIZE
                },
                "whisperasr": {
                    "model": self.WHISPERASR_MODEL,
                    "device": self.WHISPERASR_DEVICE,
                    "language": self.WHISPERASR_LANGUAGE,
                    "max_file_size": self.MAX_FILE_SIZE
                },
                "textin": {
                    "app_id": self.TEXTIN_APP_ID,
                    "secret_code": self.TEXTIN_SECRET_CODE,
                    "timeout": self.PARSE_TIMEOUT
                },
                "pypdf": {
                    "max_file_size": self.MAX_FILE_SIZE
                },
                "docx": {
                    "max_file_size": self.MAX_FILE_SIZE
                },
                "pptx": {
                    "max_file_size": self.MAX_FILE_SIZE
                },
                "excel": {
                    "max_file_size": self.MAX_FILE_SIZE,
                    "max_rows": 10000,  # Default max rows for Excel
                    "max_cols": 100      # Default max columns for Excel
                },
                "crawl4ai": {
                    "timeout": self.DOWNLOAD_TIMEOUT
                }
            }
        }


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()