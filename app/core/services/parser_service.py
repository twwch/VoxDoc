"""Main parser service"""

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Optional, Dict

from app.core.parsers.factory import ParserFactory
from app.core.services.downloader import Downloader
from app.core.utils.cleanup import CleanupManager
from app.models.document import ParsedDocument
from app.models.request import ParseRequest

logger = logging.getLogger(__name__)


class ParserService:
    """Main document parsing service"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize parser service
        
        Args:
            config: Service configuration
        """
        self.config = config or {}
        self.temp_dir = Path(self.config.get("temp_dir", "/tmp/parser"))
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        self.downloader = Downloader(config)
        # Default to 60 seconds cleanup delay, 0 for immediate cleanup
        cleanup_delay = self.config.get("cleanup_delay", 60)
        self.cleanup_manager = CleanupManager(delay=cleanup_delay)
    
    async def parse_from_url(self, request: ParseRequest) -> ParsedDocument:
        """
        Parse document from URL
        
        Args:
            request: Parse request with URL and options
            
        Returns:
            ParsedDocument: Parsed document
            
        Raises:
            Exception: If parsing fails
        """
        # Check if this is a web page URL that should be parsed with Crawl4AI
        web_parser = ParserFactory.get_parser_for_url(
            str(request.url),
            request.parser_type,
            self.config.get("parser_config", {})
        )
        
        if web_parser:
            # This is a web page, parse it directly with Crawl4AI
            logger.info(f"Parsing web page: {request.url} with {web_parser.name}")
            
            try:
                # Parse web page with timeout
                document = await asyncio.wait_for(
                    web_parser.parse(
                        None,  # Web parser doesn't need file_path
                        request.parse_method,
                        url=str(request.url),  # Pass URL in kwargs
                        include_images=request.include_images,
                        include_tables=request.include_tables,
                        max_pages=request.max_pages
                    ),
                    timeout=request.timeout
                )
                
                # Apply filters
                if not request.include_metadata:
                    # Keep minimal metadata
                    document.document_metadata.author = None
                    document.document_metadata.subject = None
                    document.document_metadata.keywords = None
                    document.document_metadata.creation_date = None
                    document.document_metadata.modification_date = None
                
                return document
                
            except asyncio.TimeoutError:
                raise TimeoutError(
                    f"Web page parsing timed out after {request.timeout} seconds"
                )
            except Exception as e:
                logger.error(f"Web page parsing failed: {str(e)}")
                raise
        
        # Not a web page, download and parse as file
        session_id = str(uuid.uuid4())
        session_dir = self.temp_dir / session_id
        
        try:
            # Download file
            logger.info(f"Downloading file from {request.url}")
            file_path = await self.downloader.download(
                str(request.url),
                session_dir
            )
            
            # Parse file
            document = await self.parse_file(file_path, request)
            
            # Schedule cleanup of the entire session directory
            # This will clean up both the downloaded file and any intermediate files
            self.cleanup_manager.schedule_cleanup(session_dir)
            
            return document
            
        except Exception as e:
            # Immediate cleanup on error
            try:
                await self.cleanup_manager.cleanup_now(session_dir)
            except Exception as cleanup_error:
                logger.warning(f"Cleanup failed after error: {cleanup_error}")
            logger.error(f"Parse from URL failed: {str(e)}")
            raise
    
    async def parse_file(
        self,
        file_path: Path,
        request: ParseRequest
    ) -> ParsedDocument:
        """
        Parse a local file
        
        Args:
            file_path: Path to file
            request: Parse request with options
            
        Returns:
            ParsedDocument: Parsed document
        """
        # Get parser config with appropriate parser type config
        parser_config = self.config.get("parser_config", {})
        
        # If TextIn parser is requested or auto-selected, pass its config
        if request.parser_type and 'textin' in str(request.parser_type).lower():
            textin_config = parser_config.get('textin', {})
            parser_config = textin_config
        elif request.parser_type == "auto":
            # For auto, we'll let the factory decide and pass all configs
            pass
        
        # Get appropriate parser
        parser = ParserFactory.get_parser_for_file(
            file_path,
            request.parser_type,
            parser_config
        )
        
        logger.info(f"Parsing {file_path} with {parser.name}")
        
        # Check file size
        if not parser.validate_file_size(file_path):
            raise ValueError(
                f"File too large for {parser.name} parser "
                f"(max: {parser.capabilities.max_file_size} bytes)"
            )
        
        # Parse with timeout
        try:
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
            
            # Apply filters
            if not request.include_metadata:
                # Keep minimal metadata
                document.document_metadata.author = None
                document.document_metadata.subject = None
                document.document_metadata.keywords = None
                document.document_metadata.creation_date = None
                document.document_metadata.modification_date = None
            
            return document
            
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Parsing timed out after {request.timeout} seconds"
            )
    
    def get_available_parsers(self) -> Dict[str, bool]:
        """
        Get available parsers status
        
        Returns:
            Dict[str, bool]: Parser availability
        """
        parser_config = self.config.get("parser_config", {})
        return ParserFactory.get_parser_status(parser_config)