"""Document data models"""

from enum import Enum
from typing import List, Optional, Dict, Any, Union

from pydantic import BaseModel, Field


class FileType(str, Enum):
    """Supported file types"""
    PDF = "PDF"
    # Microsoft Office formats
    DOC = "DOC"
    DOCX = "DOCX"
    XLS = "XLS"
    XLSX = "XLSX"
    PPT = "PPT"
    PPTX = "PPTX"
    # Data formats
    CSV = "CSV"
    # Text formats
    TEXT = "TEXT"
    MARKDOWN = "MARKDOWN"
    RTF = "RTF"
    HTML = "HTML"
    XML = "XML"
    JSON = "JSON"
    # Image formats
    IMAGE = "IMAGE"
    PNG = "PNG"
    JPG = "JPG"
    JPEG = "JPEG"
    GIF = "GIF"
    BMP = "BMP"
    # Audio/Video types
    AUDIO = "AUDIO"
    VIDEO = "VIDEO"
    MP3 = "MP3"
    WAV = "WAV"
    MP4 = "MP4"
    AVI = "AVI"
    MKV = "MKV"
    UNKNOWN = "UNKNOWN"


class ParsedTable(BaseModel):
    """Represents a parsed table"""
    title: Optional[str] = None
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    
    def to_markdown(self) -> str:
        """Convert table to markdown format"""
        lines = []
        
        if self.title:
            lines.append(f"### {self.title}\n")
        
        if self.headers:
            lines.append("| " + " | ".join(self.headers) + " |")
            lines.append("|" + "---|" * len(self.headers))
        
        for row in self.rows:
            lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
        
        return "\n".join(lines)


class ParsedImage(BaseModel):
    """Represents a parsed image"""
    name: Optional[str] = None
    alt_text: Optional[str] = None
    data: Optional[bytes] = None
    base64_data: Optional[str] = None
    url: Optional[str] = None
    mime_type: Optional[str] = None
    
    class Config:
        arbitrary_types_allowed = True
    
    def to_markdown(self) -> str:
        """Convert image to markdown format"""
        alt = self.alt_text or self.name or "image"
        src = self.url or self.name or ""
        return f"![{alt}]({src})"


class SpeakerSegment(BaseModel):
    """Represents a speech segment from a speaker"""
    speaker_id: str
    speaker_label: Optional[str] = None  # e.g., "Speaker 1", "John"
    start_time: float  # seconds
    end_time: float  # seconds
    text: str
    confidence: Optional[float] = None
    
    def to_markdown(self) -> str:
        """Convert to markdown format"""
        label = self.speaker_label or self.speaker_id
        time_range = f"[{self.start_time:.1f}s - {self.end_time:.1f}s]"
        return f"**{label}** {time_range}: {self.text}"


class PageContent(BaseModel):
    """Content from a specific page"""
    page_number: int
    raw_text: Optional[str] = None
    markdown_content: Optional[str] = None
    tables: List[ParsedTable] = Field(default_factory=list)
    images: List[ParsedImage] = Field(default_factory=list)
    headings: List[str] = Field(default_factory=list)
    paragraphs: List[str] = Field(default_factory=list)
    lists: List[str] = Field(default_factory=list)
    # Audio/Video specific fields
    speaker_segments: List[SpeakerSegment] = Field(default_factory=list)
    transcript: Optional[str] = None  # Full transcript without speaker info
    duration: Optional[float] = None  # Duration in seconds for audio/video
    word_count: Optional[int] = None
    character_count: Optional[int] = None
    
    def calculate_counts(self):
        """Calculate word and character counts"""
        if self.raw_text:
            self.character_count = len(self.raw_text)
            self.word_count = len(self.raw_text.split())
    
    def has_content(self) -> bool:
        """Check if page has any content"""
        return bool(
            (self.raw_text and self.raw_text.strip()) or
            self.headings or
            self.paragraphs or
            self.lists or
            self.tables or
            self.images
        )
    
    def to_markdown(self) -> str:
        """Convert page to markdown"""
        if self.markdown_content:
            return self.markdown_content
        
        lines = []
        lines.append(f"---\nPage: {self.page_number}\n---\n")
        
        for heading in self.headings:
            lines.append(f"## {heading}\n")
        
        for paragraph in self.paragraphs:
            lines.append(f"{paragraph}\n")
        
        for lst in self.lists:
            lines.append(f"{lst}\n")
        
        for table in self.tables:
            lines.append(table.to_markdown() + "\n")
        
        for image in self.images:
            lines.append(image.to_markdown() + "\n")
        
        if not lines[1:] and self.raw_text:
            lines.append(self.raw_text)
        
        return "\n".join(lines)


class DocumentMetadata(BaseModel):
    """Document metadata"""
    title: Optional[str] = None
    author: Optional[str] = None
    subject: Optional[str] = None
    keywords: Optional[Union[str, List[str]]] = None  # Can be string or list
    description: Optional[str] = None  # Web page description
    creation_date: Optional[str] = None
    modification_date: Optional[str] = None
    file_type: FileType = FileType.UNKNOWN
    file_size: Optional[int] = None
    custom_metadata: Optional[Dict[str, Any]] = None  # For parser-specific metadata
    total_pages: Optional[int] = None
    total_words: Optional[int] = None
    total_characters: Optional[int] = None
    parser_used: Optional[str] = None  # Track which parser was used
    # Audio/Video specific metadata
    duration: Optional[float] = None  # Duration in seconds
    sample_rate: Optional[int] = None  # Audio sample rate
    channels: Optional[int] = None  # Number of audio channels
    codec: Optional[str] = None  # Audio/Video codec
    language: Optional[str] = None  # Detected language
    num_speakers: Optional[int] = None  # Number of speakers detected
    
    def format_file_size(self) -> str:
        """Format file size for display"""
        if not self.file_size:
            return "Unknown"
        
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"


class ParsedDocument(BaseModel):
    """Complete parsed document"""
    document_metadata: DocumentMetadata
    pages: List[PageContent] = Field(default_factory=list)
    markdown_content: Optional[str] = None
    tables: List[ParsedTable] = Field(default_factory=list)
    images: List[ParsedImage] = Field(default_factory=list)
    
    def calculate_totals(self):
        """Calculate total word and character counts"""
        total_words = 0
        total_chars = 0
        
        for page in self.pages:
            if page.word_count:
                total_words += page.word_count
            if page.character_count:
                total_chars += page.character_count
        
        self.document_metadata.total_words = total_words
        self.document_metadata.total_characters = total_chars
        self.document_metadata.total_pages = len(self.pages)
    
    def to_markdown(self) -> str:
        """Convert entire document to markdown"""
        if self.markdown_content:
            return self.markdown_content
        
        lines = []
        
        # Add metadata
        if self.document_metadata.title:
            lines.append(f"# {self.document_metadata.title}\n")
        
        if self.document_metadata.author:
            lines.append(f"**Author:** {self.document_metadata.author}\n")
        
        lines.append("\n## Document Information\n")
        lines.append(f"- **File Type:** {self.document_metadata.file_type}")
        lines.append(f"- **File Size:** {self.document_metadata.format_file_size()}")
        lines.append(f"- **Total Pages:** {self.document_metadata.total_pages or 'Unknown'}")
        lines.append(f"- **Total Words:** {self.document_metadata.total_words or 'Unknown'}")
        lines.append(f"- **Parser Used:** {self.document_metadata.parser_used or 'Unknown'}")
        lines.append("\n---\n")
        
        # Add page content
        for page in self.pages:
            if page.has_content():
                lines.append(page.to_markdown())
                lines.append("\n")
        
        return "\n".join(lines)