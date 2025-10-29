"""Pipeline parser service - implements fallback parsing strategy"""

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Optional, Dict, List

from app.core.parsers.factory import ParserFactory
from app.core.parsers.parser_config import ParserConfig
from app.core.services.downloader import Downloader
from app.core.utils.cleanup import CleanupManager
from app.models.document import ParsedDocument
from app.models.request import ParseRequest, ParserType

logger = logging.getLogger(__name__)


class PipelineParserService:
    """
    Pipeline parser service that implements a fallback strategy:
    1. Try native parser for the file type
    2. If fails, try MinerU (powerful local parser)
    3. If fails, try TextIn (API-based parser)
    4. If all fail, return error
    
    Web pages use Crawl4AI directly.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize pipeline parser service
        
        Args:
            config: Service configuration
        """
        self.config = config or {}
        self.temp_dir = Path(self.config.get("temp_dir", "/tmp/parser"))
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        self.downloader = Downloader(config)
        cleanup_delay = self.config.get("cleanup_delay", 60)
        self.cleanup_manager = CleanupManager(delay=cleanup_delay)
        
        # Get parser config
        self.parser_config = self.config.get("parser_config", {})
    
    async def parse_web_page(self, request: ParseRequest) -> ParsedDocument:
        """
        Parse web page using Crawl4AI
        
        Args:
            request: Parse request
            
        Returns:
            ParsedDocument: Parsed web page
            
        Raises:
            Exception: If parsing fails
        """
        try:
            # Get Crawl4AI parser
            parser = ParserFactory.get_parser(ParserType.CRAWL4AI, self.parser_config)
            
            if not parser.is_available():
                raise ValueError("Crawl4AI parser is not available")
            
            logger.info(f"Parsing web page with Crawl4AI: {request.url}")
            
            # Parse web page
            document = await asyncio.wait_for(
                parser.parse(
                    None,  # Web parser doesn't need file_path
                    request.parse_method,
                    url=str(request.url),
                    include_images=request.include_images,
                    include_tables=request.include_tables,
                    max_pages=request.max_pages
                ),
                timeout=request.timeout
            )
            
            # Record parser used
            document.document_metadata.parser_used = "Crawl4AI"
            document.document_metadata.custom_metadata = {
                "pipeline_used": False,
                "parsers_tried": ["Crawl4AI"]
            }
            
            return document
            
        except Exception as e:
            logger.error(f"Crawl4AI parsing failed: {e}")
            raise
    
    async def parse_with_pipeline(self, request: ParseRequest) -> ParsedDocument:
        """
        Parse document using pipeline fallback strategy
        
        Args:
            request: Parse request
            
        Returns:
            ParsedDocument: Parsed document
            
        Raises:
            Exception: If all parsers fail
        """
        session_id = str(uuid.uuid4())
        session_dir = self.temp_dir / session_id
        
        try:
            # Download file
            logger.info(f"Downloading file from {request.url}")
            file_path = await self.downloader.download(
                str(request.url),
                session_dir
            )
            
            # Determine pipeline order based on file type
            pipeline_order = self._get_pipeline_for_file(file_path)
            
            logger.info(f"Pipeline order for {file_path.suffix}: {[str(p) for p in pipeline_order]}")
            
            # Try each parser in the pipeline
            errors = []
            parsers_tried = []
            
            for parser_type in pipeline_order:
                try:
                    logger.info(f"Trying parser: {parser_type}")
                    parsers_tried.append(str(parser_type))
                    
                    # Get parser with appropriate config
                    parser_config = self._get_parser_config(parser_type)
                    parser = ParserFactory.get_parser(parser_type, parser_config)
                    
                    # Check if parser is available
                    if not parser.is_available():
                        logger.warning(f"Parser {parser_type} is not available, skipping")
                        errors.append((str(parser_type), "Parser not available"))
                        continue
                    
                    # Check if parser supports this file
                    if not parser.supports_file(file_path):
                        logger.warning(f"Parser {parser_type} doesn't support {file_path.suffix}, skipping")
                        errors.append((str(parser_type), f"Doesn't support {file_path.suffix}"))
                        continue
                    
                    # Try parsing
                    document = await asyncio.wait_for(
                        parser.parse(
                            file_path,
                            request.parse_method,
                            include_images=request.include_images,
                            include_tables=request.include_tables,
                            max_pages=request.max_pages
                        ),
                        timeout=request.timeout
                    )
                    
                    # Check if the document has meaningful content
                    if not self._has_meaningful_content(document):
                        logger.warning(f"Parser {parser_type} returned empty content or only images, trying next parser")
                        errors.append((str(parser_type), "Empty content or only images"))
                        continue
                    
                    # Success! Add pipeline metadata
                    document.document_metadata.parser_used = str(parser_type)
                    document.document_metadata.custom_metadata = {
                        "pipeline_used": True,
                        "parsers_tried": parsers_tried,
                        "pipeline_position": parsers_tried.index(str(parser_type)) + 1
                    }
                    
                    logger.info(f"Successfully parsed with {parser_type}")
                    
                    # Schedule cleanup
                    self.cleanup_manager.schedule_cleanup(session_dir)
                    
                    return document
                    
                except asyncio.TimeoutError:
                    error_msg = f"Timeout after {request.timeout} seconds"
                    logger.warning(f"Parser {parser_type} failed: {error_msg}")
                    errors.append((str(parser_type), error_msg))
                except Exception as e:
                    error_msg = str(e)
                    logger.warning(f"Parser {parser_type} failed: {error_msg}")
                    errors.append((str(parser_type), error_msg))
            
            # All parsers failed
            error_report = "\n".join([f"  - {parser}: {error}" for parser, error in errors])
            raise Exception(
                f"All parsers in pipeline failed for {file_path.name}:\n{error_report}"
            )
            
        except Exception as e:
            # Cleanup on error
            try:
                await self.cleanup_manager.cleanup_now(session_dir)
            except Exception as cleanup_error:
                logger.warning(f"Cleanup failed: {cleanup_error}")
            
            logger.error(f"Pipeline parsing failed: {e}")
            raise
    
    def _has_meaningful_content(self, document: ParsedDocument) -> bool:
        """
        Check if the document has meaningful text content (not just empty or images)
        
        Args:
            document: Parsed document to check
            
        Returns:
            bool: True if document has meaningful text content
        """
        # Check if document has any markdown content
        if document.markdown_content and document.markdown_content.strip():
            # Check if markdown is not just metadata or empty sections
            content_lines = document.markdown_content.strip().split('\n')
            # Filter out metadata lines and empty lines
            meaningful_lines = [
                line for line in content_lines 
                if line.strip() and 
                not line.startswith('#') and  # Headers might be auto-generated
                not line.startswith('---') and  # Separators
                not line.startswith('- **') and  # Metadata lines
                not line.startswith('**') and  # Bold metadata
                not line.startswith('Page:') and  # Page markers
                not line.startswith('![')  # Image references
            ]
            if meaningful_lines:
                # Check if there's actual text content
                text_content = ' '.join(meaningful_lines)
                if len(text_content.strip()) > 10:  # At least 10 characters of actual text
                    return True
        
        # Check pages for content
        has_text = False
        for page in document.pages:
            # Check for text content in various fields
            if page.raw_text and page.raw_text.strip():
                has_text = True
                break
            
            if page.markdown_content and page.markdown_content.strip():
                # Similar check as above for page-level markdown
                content_lines = page.markdown_content.strip().split('\n')
                meaningful_lines = [
                    line for line in content_lines 
                    if line.strip() and 
                    not line.startswith('Page:') and
                    not line.startswith('---') and
                    not line.startswith('![')
                ]
                if meaningful_lines:
                    text_content = ' '.join(meaningful_lines)
                    if len(text_content.strip()) > 10:
                        has_text = True
                        break
            
            # Check structured content
            if page.headings or page.paragraphs or page.lists:
                # Check if these have actual text
                all_text = ' '.join(page.headings + page.paragraphs + page.lists)
                if all_text.strip():
                    has_text = True
                    break
            
            # Check tables for text content
            if page.tables:
                for table in page.tables:
                    if table.headers or table.rows:
                        # Table has content
                        has_text = True
                        break
                if has_text:
                    break
            
            # Check transcript for audio/video
            if page.transcript and page.transcript.strip():
                has_text = True
                break
            
            # Check speaker segments for audio/video
            if page.speaker_segments:
                for segment in page.speaker_segments:
                    if segment.text and segment.text.strip():
                        has_text = True
                        break
                if has_text:
                    break
        
        # Document is considered empty if it only has images and no text
        if not has_text:
            logger.info(f"Document appears to be empty or contains only images")
            return False
        
        return True
    
    def _get_pipeline_for_file(self, file_path: Path) -> List[ParserType]:
        """
        Get pipeline order for a specific file type
        
        Args:
            file_path: File to parse
            
        Returns:
            List[ParserType]: Ordered list of parsers to try
        """
        ext = file_path.suffix.lower()
        
        # Get pipeline from centralized configuration
        return ParserConfig.get_pipeline_for_file(ext)
    
    def _get_parser_config(self, parser_type: ParserType) -> Optional[Dict]:
        """
        Get configuration for specific parser
        
        Args:
            parser_type: Parser type
            
        Returns:
            Optional[Dict]: Parser configuration
        """
        if parser_type == ParserType.TEXTIN and 'textin' in self.parser_config:
            return self.parser_config['textin']
        elif str(parser_type).lower() in self.parser_config:
            return self.parser_config[str(parser_type).lower()]
        return self.parser_config
    
    def get_pipeline_order(self) -> Dict[str, List[str]]:
        """
        Get pipeline order for all file types
        
        Returns:
            Dict[str, List[str]]: Pipeline order by file extension
        """
        return {
            "pdf": ["PyPDF", "MinerU", "TextIn"],
            "docx": ["DOCX", "MinerU", "TextIn"],
            "xlsx": ["Excel", "MinerU", "TextIn"],
            "pptx": ["PPTX", "MinerU", "TextIn"],
            "audio/video": ["WhisperX", "WhisperASR"],
            "web": ["Crawl4AI"],
            "default": ["MinerU", "TextIn"]
        }
    
    def get_parser_status(self) -> Dict[str, bool]:
        """
        Get status of all parsers
        
        Returns:
            Dict[str, bool]: Parser availability
        """
        return ParserFactory.get_parser_status(self.parser_config)