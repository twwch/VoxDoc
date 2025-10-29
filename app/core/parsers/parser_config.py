"""Centralized parser configuration and priority management"""

from typing import Dict, List
from app.models.request import ParserType


class ParserConfig:
    """Centralized configuration for parser priorities and pipelines"""
    
    # Extension to parser priority mapping
    # This defines which parsers to try for each file extension, in order
    EXTENSION_PARSERS: Dict[str, List[ParserType]] = {
        # PDF Documents
        '.pdf': [ParserType.PYPDF, ParserType.MINERU, ParserType.TEXTIN],
        
        # Word Documents
        '.doc': [ParserType.DOCX, ParserType.MINERU, ParserType.TEXTIN],
        '.docx': [ParserType.DOCX, ParserType.MINERU, ParserType.TEXTIN],
        
        # Excel Spreadsheets
        '.xls': [ParserType.EXCEL, ParserType.MINERU, ParserType.TEXTIN],
        '.xlsx': [ParserType.EXCEL, ParserType.MINERU, ParserType.TEXTIN],
        '.csv': [ParserType.EXCEL, ParserType.MINERU, ParserType.TEXTIN],
        
        # PowerPoint Presentations
        '.ppt': [ParserType.PPTX, ParserType.MINERU, ParserType.TEXTIN],
        '.pptx': [ParserType.PPTX, ParserType.MINERU, ParserType.TEXTIN],
        
        # Images (OCR)
        '.png': [ParserType.MINERU, ParserType.TEXTIN],
        '.jpg': [ParserType.MINERU, ParserType.TEXTIN],
        '.jpeg': [ParserType.MINERU, ParserType.TEXTIN],
        '.gif': [ParserType.MINERU, ParserType.TEXTIN],
        '.bmp': [ParserType.MINERU, ParserType.TEXTIN],
        '.tiff': [ParserType.MINERU, ParserType.TEXTIN],
        '.tif': [ParserType.MINERU, ParserType.TEXTIN],
        '.webp': [ParserType.MINERU, ParserType.TEXTIN],
        
        # Audio Files
        '.mp3': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.wav': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.m4a': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.flac': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.ogg': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.wma': [ParserType.WHISPERX, ParserType.WHISPERASR],
        
        # Video Files
        '.mp4': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.avi': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.mkv': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.mov': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.wmv': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.flv': [ParserType.WHISPERX, ParserType.WHISPERASR],
        '.webm': [ParserType.WHISPERX, ParserType.WHISPERASR],
        
        # Web Content
        '.html': [ParserType.CRAWL4AI],
        '.htm': [ParserType.CRAWL4AI],
        
        # Text and Code Files
        '.txt': [ParserType.PLAINTEXT, ParserType.MINERU],
        '.md': [ParserType.PLAINTEXT, ParserType.MINERU],
        '.markdown': [ParserType.PLAINTEXT, ParserType.MINERU],
        '.rst': [ParserType.PLAINTEXT, ParserType.MINERU],
        '.log': [ParserType.PLAINTEXT, ParserType.MINERU],
        '.rtf': [ParserType.PLAINTEXT, ParserType.MINERU],
        
        # Programming Languages
        '.py': [ParserType.PLAINTEXT],
        '.pyw': [ParserType.PLAINTEXT],
        '.pyx': [ParserType.PLAINTEXT],
        '.pyi': [ParserType.PLAINTEXT],
        '.js': [ParserType.PLAINTEXT],
        '.jsx': [ParserType.PLAINTEXT],
        '.ts': [ParserType.PLAINTEXT],
        '.tsx': [ParserType.PLAINTEXT],
        '.java': [ParserType.PLAINTEXT],
        '.kt': [ParserType.PLAINTEXT],
        '.scala': [ParserType.PLAINTEXT],
        '.cpp': [ParserType.PLAINTEXT],
        '.cc': [ParserType.PLAINTEXT],
        '.c': [ParserType.PLAINTEXT],
        '.h': [ParserType.PLAINTEXT],
        '.hpp': [ParserType.PLAINTEXT],
        '.cs': [ParserType.PLAINTEXT],
        '.vb': [ParserType.PLAINTEXT],
        '.go': [ParserType.PLAINTEXT],
        '.rs': [ParserType.PLAINTEXT],
        '.swift': [ParserType.PLAINTEXT],
        '.m': [ParserType.PLAINTEXT],
        '.rb': [ParserType.PLAINTEXT],
        '.php': [ParserType.PLAINTEXT],
        '.pl': [ParserType.PLAINTEXT],
        '.lua': [ParserType.PLAINTEXT],
        '.r': [ParserType.PLAINTEXT],
        '.R': [ParserType.PLAINTEXT],
        
        # Shell Scripts
        '.sh': [ParserType.PLAINTEXT],
        '.bash': [ParserType.PLAINTEXT],
        '.zsh': [ParserType.PLAINTEXT],
        '.fish': [ParserType.PLAINTEXT],
        '.ps1': [ParserType.PLAINTEXT],
        '.psm1': [ParserType.PLAINTEXT],
        '.bat': [ParserType.PLAINTEXT],
        '.cmd': [ParserType.PLAINTEXT],
        
        # Query Languages
        '.sql': [ParserType.PLAINTEXT],
        '.hql': [ParserType.PLAINTEXT],
        '.cql': [ParserType.PLAINTEXT],
        
        # Web Files
        '.css': [ParserType.PLAINTEXT],
        '.scss': [ParserType.PLAINTEXT],
        '.sass': [ParserType.PLAINTEXT],
        '.less': [ParserType.PLAINTEXT],
        '.vue': [ParserType.PLAINTEXT],
        '.svelte': [ParserType.PLAINTEXT],
        
        # Data and Config Files
        '.json': [ParserType.PLAINTEXT],
        '.jsonl': [ParserType.PLAINTEXT],
        '.xml': [ParserType.PLAINTEXT],
        '.yaml': [ParserType.PLAINTEXT],
        '.yml': [ParserType.PLAINTEXT],
        '.toml': [ParserType.PLAINTEXT],
        '.ini': [ParserType.PLAINTEXT],
        '.cfg': [ParserType.PLAINTEXT],
        '.conf': [ParserType.PLAINTEXT],
        '.config': [ParserType.PLAINTEXT],
        '.env': [ParserType.PLAINTEXT],
        '.properties': [ParserType.PLAINTEXT],
        '.gitignore': [ParserType.PLAINTEXT],
        '.dockerignore': [ParserType.PLAINTEXT],
        '.editorconfig': [ParserType.PLAINTEXT],
    }
    
    # General parser priority when no specific extension match
    # Local parsers first, then API-based parsers
    GENERAL_PRIORITY: List[ParserType] = [
        ParserType.PLAINTEXT,  # Fast text/code parser
        ParserType.MINERU,     # Most capable local parser
        ParserType.PYPDF,      # Lightweight PDF fallback
        ParserType.DOCX,       # Word documents
        ParserType.EXCEL,      # Spreadsheets
        ParserType.PPTX,       # Presentations
        ParserType.WHISPERX,   # Audio/video transcription
        ParserType.WHISPERASR, # Audio/video transcription fallback
        ParserType.CRAWL4AI,   # Web pages
        ParserType.TEXTIN,     # API-based parser as last resort
    ]
    
    @classmethod
    def get_parsers_for_extension(cls, extension: str) -> List[ParserType]:
        """
        Get ordered list of parsers for a file extension
        
        Args:
            extension: File extension (with or without dot)
            
        Returns:
            List of parser types in priority order
        """
        # Ensure extension starts with dot
        if not extension.startswith('.'):
            extension = f'.{extension}'
        
        # Return specific parsers or general priority
        return cls.EXTENSION_PARSERS.get(extension.lower(), cls.GENERAL_PRIORITY[:])
    
    @classmethod
    def get_pipeline_for_file(cls, extension: str) -> List[ParserType]:
        """
        Get pipeline (with fallbacks) for a file extension
        This is used by PipelineService
        
        Args:
            extension: File extension
            
        Returns:
            List of parsers to try in order
        """
        return cls.get_parsers_for_extension(extension)
    
    @classmethod
    def get_all_supported_extensions(cls) -> List[str]:
        """
        Get all supported file extensions
        
        Returns:
            Sorted list of all supported extensions
        """
        return sorted(list(cls.EXTENSION_PARSERS.keys()))
    
    @classmethod
    def get_extensions_for_parser(cls, parser_type: ParserType) -> List[str]:
        """
        Get all extensions that a specific parser can handle
        
        Args:
            parser_type: Parser type to check
            
        Returns:
            List of extensions this parser handles
        """
        extensions = []
        for ext, parsers in cls.EXTENSION_PARSERS.items():
            if parser_type in parsers:
                extensions.append(ext)
        return sorted(extensions)
    
    @classmethod
    def get_parser_extension_map(cls) -> Dict[ParserType, List[str]]:
        """
        Get mapping of parsers to their supported extensions
        
        Returns:
            Dictionary mapping parser types to extension lists
        """
        parser_map = {}
        for parser_type in ParserType:
            if parser_type == ParserType.AUTO:
                continue
            extensions = cls.get_extensions_for_parser(parser_type)
            if extensions:
                parser_map[parser_type] = extensions
        return parser_map
    
    @classmethod
    def is_web_extension(cls, extension: str) -> bool:
        """
        Check if extension is for web content
        
        Args:
            extension: File extension
            
        Returns:
            True if web content extension
        """
        if not extension.startswith('.'):
            extension = f'.{extension}'
        return extension.lower() in ['.html', '.htm']
    
    @classmethod
    def get_default_pipeline(cls) -> List[ParserType]:
        """
        Get default pipeline for unknown file types
        
        Returns:
            Default parser pipeline
        """
        return [ParserType.MINERU, ParserType.TEXTIN]