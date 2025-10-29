"""Parser factory for creating appropriate parsers"""

import logging
from pathlib import Path
from typing import Optional, Dict, Type, List

from app.core.parsers.base import BaseParser
from app.core.parsers.mineru import MinerUParser
from app.models.document import FileType
from app.core.parsers.pypdf import PyPDFParser
from app.core.parsers.whisperx import WhisperXParser
from app.core.parsers.whisperasr import WhisperASRParser
from app.core.parsers.docx import DocxParser
from app.core.parsers.pptx import PptxParser
from app.core.parsers.excel import ExcelParser
from app.core.parsers.crawl4ai import Crawl4AIParser
from app.core.parsers.textin import TextInParser
from app.core.parsers.plaintext import PlainTextParser
from app.core.parsers.vibevoice_native import VibeVoiceNativeParser
from app.core.parsers.parser_config import ParserConfig
from app.models.request import ParserType

logger = logging.getLogger(__name__)


class ParserFactory:
    """Factory for creating document parsers"""

    # Registry of available parsers
    _parsers: Dict[str, Type[BaseParser]] = {
        ParserType.MINERU: MinerUParser,
        ParserType.PYPDF: PyPDFParser,
        ParserType.WHISPERX: WhisperXParser,
        ParserType.WHISPERASR: WhisperASRParser,
        ParserType.DOCX: DocxParser,
        ParserType.PPTX: PptxParser,
        ParserType.EXCEL: ExcelParser,
        ParserType.CRAWL4AI: Crawl4AIParser,
        ParserType.TEXTIN: TextInParser,
        ParserType.PLAINTEXT: PlainTextParser,
        ParserType.VIBEVOICE: VibeVoiceNativeParser,
    }

    # Parser instances cache
    _instances: Dict[str, BaseParser] = {}

    @classmethod
    def register_parser(cls, name: str, parser_class: Type[BaseParser]):
        """
        Register a new parser
        
        Args:
            name: Parser name
            parser_class: Parser class
        """
        cls._parsers[name] = parser_class
        logger.info(f"Registered parser: {name}")

    @classmethod
    def get_parser(
            cls,
            parser_type: ParserType = ParserType.AUTO,
            config: Optional[Dict] = None
    ) -> BaseParser:
        """
        Get a parser instance
        
        Args:
            parser_type: Type of parser to create
            config: Parser configuration
            
        Returns:
            BaseParser: Parser instance
            
        Raises:
            ValueError: If parser type is not available
        """
        # Auto-select parser
        if parser_type == ParserType.AUTO:
            # Try to extract file extension from config if available
            file_ext = config.get('file_extension') if config else None
            parser_type = cls._select_best_parser(file_ext)

        # Check if parser is registered
        if parser_type not in cls._parsers:
            raise ValueError(f"Parser type '{parser_type}' is not registered")

        # Create or get cached instance
        cache_key = f"{parser_type}_{hash(str(config))}"
        if cache_key not in cls._instances:
            parser_class = cls._parsers[parser_type]

            # For TextIn parser, ensure we pass the correct config
            if parser_type == ParserType.TEXTIN:
                # If config has a 'textin' key, use that, otherwise use the whole config
                if config and 'textin' in config:
                    parser_config = config['textin']
                else:
                    parser_config = config
                parser = parser_class(parser_config)
            else:
                parser = parser_class(config)

            # Check if parser is available
            if not parser.is_available():
                raise ValueError(f"Parser '{parser_type}' is not available (dependencies not installed)")

            cls._instances[cache_key] = parser
            logger.info(f"Created parser instance: {parser_type}")

        return cls._instances[cache_key]

    @classmethod
    def get_parser_unchecked(
        cls,
        parser_type: ParserType,
        config: Optional[Dict] = None
    ) -> Optional[BaseParser]:
        """
        Get a parser instance without checking availability
        
        Args:
            parser_type: Type of parser to create
            config: Parser configuration
            
        Returns:
            BaseParser: Parser instance or None if not registered
        """
        if parser_type not in cls._parsers:
            return None
            
        try:
            parser_class = cls._parsers[parser_type]
            
            # For TextIn parser, ensure we pass the correct config
            if parser_type == ParserType.TEXTIN:
                if config and 'textin' in config:
                    parser_config = config['textin']
                else:
                    parser_config = config
                parser = parser_class(parser_config)
            else:
                parser = parser_class(config)
            
            return parser
        except Exception as e:
            logger.debug(f"Failed to create {parser_type}: {e}")
            return None
    
    @classmethod
    def get_available_parsers(cls, config: Optional[Dict] = None) -> List[str]:
        """
        Get list of available parsers
        
        Args:
            config: Optional configuration dict with parser configs
            
        Returns:
            List[str]: Available parser names
        """
        available = []
        for name, parser_class in cls._parsers.items():
            try:
                # Get config for this specific parser
                parser_config = None
                if config:
                    if name == ParserType.TEXTIN and 'textin' in config:
                        parser_config = config['textin']
                    elif str(name).lower() in config:
                        parser_config = config[str(name).lower()]

                parser = parser_class(parser_config)
                if parser.is_available():
                    available.append(name)
            except Exception as e:
                logger.debug(f"Parser {name} check failed: {e}")

        return available

    @classmethod
    def get_parser_for_file(
            cls,
            file_path: Path,
            preferred_parser: Optional[ParserType] = None,
            config: Optional[Dict] = None
    ) -> BaseParser:
        """
        Get best parser for a specific file
        
        Args:
            file_path: File to parse
            preferred_parser: Preferred parser type
            config: Parser configuration
            
        Returns:
            BaseParser: Best parser for the file
            
        Raises:
            ValueError: If no suitable parser found
        """
        # Try preferred parser first
        if preferred_parser and preferred_parser != ParserType.AUTO:
            try:
                # Get the right config for the preferred parser
                parser_specific_config = config
                if config and preferred_parser == ParserType.TEXTIN and 'textin' in config:
                    parser_specific_config = config['textin']
                elif config and str(preferred_parser).lower() in config:
                    parser_specific_config = config[str(preferred_parser).lower()]

                parser = cls.get_parser(preferred_parser, parser_specific_config)
                if parser.supports_file(file_path):
                    return parser
            except Exception as e:
                logger.warning(f"Preferred parser {preferred_parser} failed: {e}")

        # Check file extension and select appropriate parser
        ext = file_path.suffix.lower()

        # Map extensions to parser types
        # Priority: Local parsers first, then API-based parsers (to save API calls)
        extension_parser_map = {
            # PDF - Local parsers first, TextIn as fallback for complex docs
            '.pdf': [ParserType.PYPDF, ParserType.MINERU, ParserType.TEXTIN],
            # Word documents - Native parser first, MinerU can also handle
            '.docx': [ParserType.DOCX, ParserType.MINERU, ParserType.TEXTIN],
            '.doc': [ParserType.DOCX, ParserType.MINERU, ParserType.TEXTIN],
            # PowerPoint - Native parser first, MinerU can also handle
            '.pptx': [ParserType.PPTX, ParserType.MINERU, ParserType.TEXTIN],
            '.ppt': [ParserType.PPTX, ParserType.MINERU, ParserType.TEXTIN],
            # Excel/CSV - Native parser first
            '.xlsx': [ParserType.EXCEL, ParserType.TEXTIN],
            '.xls': [ParserType.EXCEL, ParserType.TEXTIN],
            '.csv': [ParserType.EXCEL],
            # Image formats - MinerU can handle these for OCR
            '.png': [ParserType.MINERU, ParserType.TEXTIN],
            '.jpg': [ParserType.MINERU, ParserType.TEXTIN],
            '.jpeg': [ParserType.MINERU, ParserType.TEXTIN],
            # Audio/Video
            '.mp3': [ParserType.WHISPERX],
            '.wav': [ParserType.WHISPERX],
            '.m4a': [ParserType.WHISPERX],
            '.mp4': [ParserType.WHISPERX],
            '.avi': [ParserType.WHISPERX],
            '.mkv': [ParserType.WHISPERX],
            '.mov': [ParserType.WHISPERX],
        }

        # Try parsers based on file extension
        if ext in extension_parser_map:
            for parser_type in extension_parser_map[ext]:
                try:
                    # Get the right config for this parser type
                    parser_specific_config = config
                    if config and parser_type == ParserType.TEXTIN and 'textin' in config:
                        parser_specific_config = config['textin']
                    elif config and str(parser_type).lower() in config:
                        parser_specific_config = config[str(parser_type).lower()]

                    parser = cls.get_parser(parser_type, parser_specific_config)
                    if parser.is_available() and parser.supports_file(file_path):
                        logger.info(f"Selected {parser_type} parser for {file_path}")
                        return parser
                except Exception as e:
                    logger.debug(f"Parser {parser_type} not suitable: {e}")
                    continue

        # Find suitable parser for other file types
        for parser_type in cls._parsers:
            if parser_type == ParserType.AUTO:
                continue

            try:
                parser = cls.get_parser(parser_type, config)
                if parser.supports_file(file_path):
                    logger.info(f"Selected parser {parser_type} for {file_path}")
                    return parser
            except Exception as e:
                logger.debug(f"Parser {parser_type} not suitable: {e}")

        # Use MinerU as fallback if no suitable parser found
        try:
            logger.info(f"No specific parser found for {file_path}, trying MinerU as fallback")
            mineru_parser = cls.get_parser(ParserType.MINERU, config)
            if mineru_parser.is_available():
                logger.info(f"Using MinerU as fallback parser for {file_path}")
                return mineru_parser
        except Exception as e:
            logger.warning(f"MinerU fallback failed: {e}")

        raise ValueError(f"No suitable parser found for {file_path}")

    @classmethod
    def _select_best_parser(cls, file_extension: Optional[str] = None) -> ParserType:
        """
        Select the best available parser based on file extension or general priority
        
        Args:
            file_extension: Optional file extension (e.g., '.pdf', '.docx')
            
        Returns:
            ParserType: Best parser type
        """
        # If file extension is provided, try specific parsers first
        if file_extension:
            ext = file_extension.lower()
            
            # Get parsers for this extension from centralized config
            extension_parsers = ParserConfig.get_parsers_for_extension(ext)
            
            # Try extension-specific parsers first
            if extension_parsers:
                for parser_type in extension_parsers:
                    try:
                        parser = cls._parsers[parser_type]()
                        if parser.is_available():
                            logger.info(f"Auto-selected {parser_type} for {ext} file")
                            return parser_type
                    except Exception as e:
                        logger.debug(f"Parser {parser_type} not available: {e}")

        # Fall back to general priority order from centralized config
        priority = ParserConfig.GENERAL_PRIORITY

        for parser_type in priority:
            try:
                parser = cls._parsers[parser_type]()
                if parser.is_available():
                    logger.info(f"Auto-selected parser: {parser_type}")
                    return parser_type
            except Exception as e:
                logger.debug(f"Parser {parser_type} not available: {e}")

        raise ValueError("No parsers available")

    @classmethod
    def get_parser_status(cls, config: Optional[Dict] = None) -> Dict[str, bool]:
        """
        Get status of all registered parsers
        
        Args:
            config: Optional configuration dict with parser configs
            
        Returns:
            Dict[str, bool]: Parser availability status
        """
        status = {}
        for name, parser_class in cls._parsers.items():
            if name == ParserType.AUTO:
                continue
            try:
                # Get config for this specific parser
                parser_config = None
                if config:
                    if name == ParserType.TEXTIN and 'textin' in config:
                        parser_config = config['textin']
                    elif str(name).lower() in config:
                        parser_config = config[str(name).lower()]

                parser = parser_class(parser_config)
                status[name] = parser.is_available()
            except Exception:
                status[name] = False

        return status

    @classmethod
    def get_parser_for_url(
            cls,
            url: str,
            preferred_parser: Optional[ParserType] = None,
            config: Optional[Dict] = None
    ) -> BaseParser:
        """
        Get best parser for a URL
        
        Args:
            url: URL to parse
            preferred_parser: Preferred parser type
            config: Parser configuration
            
        Returns:
            BaseParser: Best parser for the URL (None if it's a file download)
            
        Raises:
            ValueError: If no suitable parser found
        """
        # Check if it's a web page URL or a file download
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)

            # Check if it's HTTP(S) protocol
            if parsed.scheme in ['http', 'https']:
                path = parsed.path.lower()

                # Dynamically get all supported file extensions
                all_supported_extensions = cls.get_all_supported_extensions(config)
                
                # Exclude web-specific extensions as they should be handled by Crawl4AI
                web_extensions = {'.html', '.htm'}
                file_extensions = [ext for ext in all_supported_extensions if ext not in web_extensions]

                # If it's a direct file download URL, return None (let file parser handle it)
                for ext in file_extensions:
                    if path.endswith(ext):
                        # This is a file download, not a web page
                        # Even if user specified a parser, we need to download first
                        return None

                # It's a web page, not a file download
                # Only use Crawl4AI for actual web pages
                if preferred_parser is None or preferred_parser == ParserType.CRAWL4AI or preferred_parser == ParserType.AUTO:
                    try:
                        crawl4ai_parser = cls.get_parser(ParserType.CRAWL4AI, config)
                        if crawl4ai_parser.is_available():
                            logger.info(f"Selected Crawl4AI parser for web page: {url}")
                            return crawl4ai_parser
                    except Exception as e:
                        logger.warning(f"Crawl4AI not available: {e}")
                        # Fall back to MinerU for web pages if Crawl4AI is not available
                        try:
                            mineru_parser = cls.get_parser(ParserType.MINERU, config)
                            if mineru_parser.is_available():
                                logger.info(f"Using MinerU as fallback for web page: {url}")
                                return mineru_parser
                        except Exception as e:
                            logger.warning(f"MinerU fallback failed: {e}")
                else:
                    # User specified a non-web parser for a web page URL
                    # Return None to treat it as a regular download
                    logger.info(f"User specified {preferred_parser} for web page, will attempt download")
                    return None

        except Exception as e:
            logger.debug(f"URL parsing failed: {e}")

        return None  # Not a web page URL or unable to parse

    @classmethod
    def get_supported_formats(cls, config: Optional[Dict] = None) -> Dict[str, List[str]]:
        """
        Get all supported file formats organized by parser
        
        Args:
            config: Optional configuration dict with parser configs
            
        Returns:
            Dict mapping parser names to lists of supported extensions
        """
        supported_formats = {}

        for parser_type in cls._parsers:
            if parser_type == ParserType.AUTO:
                continue

            try:
                # Get config for this specific parser
                parser_config = None
                if config:
                    if parser_type == ParserType.TEXTIN and 'textin' in config:
                        parser_config = config['textin']
                    elif str(parser_type).lower() in config:
                        parser_config = config[str(parser_type).lower()]

                parser = cls.get_parser(parser_type, parser_config)
                if not parser.is_available():
                    continue

                # Get supported extensions for this parser
                extensions = []

                # Map FileType enums to file extensions
                for file_type in parser.capabilities.supported_formats:
                    if file_type == FileType.PDF:
                        extensions.append('.pdf')
                    elif file_type == FileType.DOC:
                        extensions.append('.doc')
                    elif file_type == FileType.DOCX:
                        extensions.append('.docx')
                    elif file_type == FileType.XLS:
                        extensions.append('.xls')
                    elif file_type == FileType.XLSX:
                        extensions.append('.xlsx')
                    elif file_type == FileType.PPT:
                        extensions.append('.ppt')
                    elif file_type == FileType.PPTX:
                        extensions.append('.pptx')
                    elif file_type == FileType.CSV:
                        extensions.append('.csv')
                    elif file_type == FileType.PNG:
                        extensions.append('.png')
                    elif file_type == FileType.JPG:
                        extensions.append('.jpg')
                    elif file_type == FileType.JPEG:
                        extensions.append('.jpeg')
                    elif file_type == FileType.GIF:
                        extensions.append('.gif')
                    elif file_type == FileType.BMP:
                        extensions.append('.bmp')
                    elif file_type == FileType.TEXT:
                        extensions.extend(['.txt', '.text'])
                    elif file_type == FileType.MARKDOWN:
                        extensions.extend(['.md', '.markdown'])
                    elif file_type == FileType.HTML:
                        extensions.extend(['.html', '.htm'])
                    elif file_type == FileType.XML:
                        extensions.append('.xml')
                    elif file_type == FileType.JSON:
                        extensions.append('.json')
                    elif file_type == FileType.RTF:
                        extensions.append('.rtf')
                    elif file_type == FileType.AUDIO:
                        extensions.extend(['.mp3', '.wav', '.m4a', '.flac', '.ogg', '.wma'])
                    elif file_type == FileType.VIDEO:
                        extensions.extend(['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'])

                if extensions:
                    supported_formats[str(parser_type)] = sorted(list(set(extensions)))

            except Exception as e:
                logger.debug(f"Failed to get formats for {parser_type}: {e}")

        return supported_formats

    @classmethod
    def get_all_supported_extensions(cls, config: Optional[Dict] = None) -> List[str]:
        """
        Get a unified list of all supported file extensions
        
        Args:
            config: Optional configuration dict with parser configs
            
        Returns:
            List of all supported file extensions
        """
        # Get from centralized config
        return ParserConfig.get_all_supported_extensions()
