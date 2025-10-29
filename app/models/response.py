"""Response models for API endpoints"""

from typing import Optional, Dict

from pydantic import BaseModel, Field

from .document import ParsedDocument


class ParseResponse(BaseModel):
    """Standard API response model"""
    code: int = Field(0, description="Status code: 0 for success, 1 for error")
    message: str = Field("success", description="Response message")
    data: Optional[ParsedDocument] = Field(None, description="Parsed document data")
    
    @classmethod
    def success(cls, data: ParsedDocument, message: str = "Parse successful"):
        """Create success response"""
        return cls(code=0, message=message, data=data)
    
    @classmethod
    def error(cls, message: str, code: int = 1):
        """Create error response"""
        return cls(code=code, message=message, data=None)
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "code": 0,
                "message": "Parse successful",
                "data": {
                    "document_metadata": {
                        "title": "Sample Document",
                        "author": "John Doe",
                        "file_type": "PDF",
                        "total_pages": 10
                    },
                    "pages": []
                }
            }
        }
    }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field("healthy", description="Service status")
    service: str = Field("Document Parser Service", description="Service name")
    version: str = Field("1.0.0", description="Service version")
    parsers: Dict[str, bool] = Field(
        default_factory=dict,
        description="Available parsers and their status"
    )
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "healthy",
                "service": "Document Parser Service",
                "version": "1.0.0",
                "parsers": {
                    "mineru": True,
                    "pypdf": True,
                    "pdfplumber": True
                }
            }
        }
    }