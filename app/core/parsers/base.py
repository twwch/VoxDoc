"""Abstract base parser class"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, Any, List

from app.models.document import ParsedDocument, FileType
from app.models.request import ParseMethod


@dataclass
class ParserCapabilities:
    """Defines what a parser can do"""
    supports_ocr: bool = False
    supports_tables: bool = False
    supports_images: bool = False
    supports_formulas: bool = False
    supports_metadata: bool = True
    supported_formats: List[FileType] = None
    max_file_size: int = 104857600  # 100MB default
    requires_gpu: bool = False
    
    def __post_init__(self):
        if self.supported_formats is None:
            self.supported_formats = [FileType.PDF]


class BaseParser(ABC):
    """Abstract base class for all document parsers"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize parser with configuration
        
        Args:
            config: Parser-specific configuration
        """
        self.config = config or {}
        self._capabilities = None
    
    @property
    def name(self) -> str:
        """Return parser name"""
        return self.__class__.__name__.replace("Parser", "")
    
    @property
    @abstractmethod
    def capabilities(self) -> ParserCapabilities:
        """Return parser capabilities"""
        pass
    
    @abstractmethod
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse a document file
        
        Args:
            file_path: Path to the file to parse
            parse_method: Method to use for parsing
            **kwargs: Additional parser-specific options
            
        Returns:
            ParsedDocument: Parsed document data
            
        Raises:
            Exception: If parsing fails
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if this parser is available (dependencies installed)
        
        Returns:
            bool: True if parser can be used
        """
        pass
    
    def supports_file(self, file_path: Path) -> bool:
        """
        Check if parser supports this file type
        
        Args:
            file_path: Path to check
            
        Returns:
            bool: True if file is supported
        """
        suffix = file_path.suffix.upper().lstrip(".")
        
        # Map file extensions to FileType enum
        ext_mapping = {
            "PDF": FileType.PDF,
            "DOC": FileType.DOC,
            "DOCX": FileType.DOCX,
            "XLS": FileType.XLS,
            "XLSX": FileType.XLSX,
            "PPT": FileType.PPT,
            "PPTX": FileType.PPTX,
            "CSV": FileType.CSV,
            "TXT": FileType.TEXT,
            "MD": FileType.MARKDOWN,
            "RTF": FileType.RTF,
            "HTML": FileType.HTML,
            "HTM": FileType.HTML,
            "XML": FileType.XML,
            "JSON": FileType.JSON,
            # Image formats
            "PNG": FileType.PNG,
            "JPG": FileType.JPG,
            "JPEG": FileType.JPEG,
            "GIF": FileType.GIF,
            "BMP": FileType.BMP,
            "TIFF": FileType.IMAGE,
            "TIF": FileType.IMAGE,
            "WEBP": FileType.IMAGE,
            # Audio formats
            "MP3": FileType.AUDIO,
            "WAV": FileType.AUDIO,
            "M4A": FileType.AUDIO,
            "FLAC": FileType.AUDIO,
            "OGG": FileType.AUDIO,
            "WMA": FileType.AUDIO,
            # Video formats
            "MP4": FileType.VIDEO,
            "AVI": FileType.VIDEO,
            "MKV": FileType.VIDEO,
            "MOV": FileType.VIDEO,
            "WMV": FileType.VIDEO,
            "FLV": FileType.VIDEO,
            "WEBM": FileType.VIDEO
        }
        
        file_type = ext_mapping.get(suffix, FileType.UNKNOWN)
        return file_type in self.capabilities.supported_formats
    
    def validate_file_size(self, file_path: Path) -> bool:
        """
        Check if file size is within limits
        
        Args:
            file_path: Path to check
            
        Returns:
            bool: True if file size is acceptable
        """
        file_size = file_path.stat().st_size
        return file_size <= self.capabilities.max_file_size
    
    async def preprocess(self, file_path: Path) -> Path:
        """
        Preprocess file before parsing (optional)
        
        Args:
            file_path: Original file path
            
        Returns:
            Path: Preprocessed file path (may be same as input)
        """
        return file_path
    
    async def postprocess(self, document: ParsedDocument) -> ParsedDocument:
        """
        Postprocess parsed document (optional)
        
        Args:
            document: Parsed document
            
        Returns:
            ParsedDocument: Processed document
        """
        # Add parser name to metadata
        document.document_metadata.parser_used = self.name
        
        # Calculate totals
        document.calculate_totals()
        
        # Ensure markdown_content is generated
        if not document.markdown_content:
            document.markdown_content = document.to_markdown()
        
        return document