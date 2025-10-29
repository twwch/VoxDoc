"""Crawl4AI web parser implementation for parsing web pages"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse

from crawl4ai import AsyncWebCrawler

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, DocumentMetadata, PageContent,
    ParsedTable, FileType
)
from app.models.request import ParseMethod

logger = logging.getLogger(__name__)


class Crawl4AIParser(BaseParser):
    """Parser for web pages using Crawl4AI"""
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize Crawl4AI parser"""
        super().__init__(config)
        self.crawler = None
        self.browser_type = config.get("browser_type", "chromium") if config else "chromium"
        self.headless = config.get("headless", True) if config else True
        self.verbose = config.get("verbose", False) if config else False
        
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return Crawl4AI parser capabilities"""
        return ParserCapabilities(
            supports_ocr=False,
            supports_tables=True,
            supports_images=True,
            supports_formulas=False,
            supports_metadata=True,
            supported_formats=[
                FileType.HTML  # Only handle HTML/web pages
            ],
            max_file_size=104857600,  # 100MB
            requires_gpu=False
        )
    
    def is_available(self) -> bool:
        """Check if Crawl4AI is available"""
        try:
            from crawl4ai import AsyncWebCrawler
            return True
        except ImportError:
            logger.warning("crawl4ai is not installed")
            return False
    
    def supports_file(self, file_path: Path) -> bool:
        """Check if this is a web URL (not a file path)"""
        # This parser only handles URLs, not local files
        return False
    
    def supports_url(self, url: str) -> bool:
        """Check if this URL is a web page"""
        try:
            parsed = urlparse(url)
            # Check if it's HTTP(S) protocol
            if parsed.scheme in ['http', 'https']:
                # Check if it's not a direct file download
                path = parsed.path.lower()
                # Common file extensions to exclude
                file_extensions = [
                    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
                    '.csv', '.zip', '.rar', '.tar', '.gz', '.mp3', '.mp4', '.avi',
                    '.mkv', '.mov', '.wav', '.m4a', '.jpg', '.jpeg', '.png', '.gif',
                    '.bmp', '.svg', '.ico', '.txt', '.json', '.xml'
                ]
                
                # If path ends with a file extension, it's likely a file download
                for ext in file_extensions:
                    if path.endswith(ext):
                        return False
                
                return True
            return False
        except Exception:
            return False
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse web page from URL
        
        Note: file_path here is actually used to pass the URL
        
        Args:
            file_path: Not used for web parsing
            parse_method: Parsing method
            **kwargs: Should contain 'url' parameter
            
        Returns:
            ParsedDocument: Parsed web page content
        """
        if not self.is_available():
            raise ImportError("crawl4ai is required. Install with: pip install crawl4ai")
        
        # Get URL from kwargs
        url = kwargs.get('url')
        if not url:
            raise ValueError("URL is required for web parsing")
        
        logger.info(f"Parsing web page: {url}")
        
        try:
            # Initialize crawler
            async with AsyncWebCrawler(
                browser_type=self.browser_type,
                headless=self.headless,
                verbose=self.verbose
            ) as crawler:
                # Crawl the page
                result = await crawler.arun(
                    url=url,
                    word_count_threshold=10,
                    exclude_external_links=True,
                    remove_overlay=True,
                    magic=True  # Enable automatic content extraction
                )
                
                if not result.success:
                    raise Exception(f"Failed to crawl {url}: {result.error_message}")
                
                # Extract metadata
                metadata = DocumentMetadata(
                    file_type=FileType.HTML,
                    parser_used="Crawl4AI",
                    title=result.metadata.get('title', ''),
                    author=result.metadata.get('author', ''),
                    description=result.metadata.get('description', ''),
                    keywords=result.metadata.get('keywords', []),
                    language=result.metadata.get('language', ''),
                    custom_metadata={
                        'url': url,
                        'domain': urlparse(url).netloc,
                        'crawl_timestamp': result.metadata.get('crawl_timestamp', ''),
                        'status_code': result.status_code,
                        'response_headers': result.response_headers,
                        'links_count': len(result.links.get('internal', [])),
                        'images_count': len(result.media.get('images', [])),
                        'videos_count': len(result.media.get('videos', [])),
                        'audios_count': len(result.media.get('audios', []))
                    }
                )
                
                # Create page content
                page = PageContent(page_number=1)
                
                # Extract text content
                page.raw_text = result.cleaned_html or result.html
                
                # Extract markdown content
                markdown_content = result.markdown or ''
                
                # Parse headings from markdown
                headings = self._extract_headings_from_markdown(markdown_content)
                page.headings = headings
                
                # Extract paragraphs
                paragraphs = self._extract_paragraphs_from_markdown(markdown_content)
                page.paragraphs = paragraphs
                
                # Extract tables if present
                tables = self._extract_tables_from_html(result.html)
                
                # Extract links
                links = result.links.get('internal', []) + result.links.get('external', [])
                page.lists = [f"[{link.get('text', 'Link')}]({link.get('href', '')})" for link in links]  # All links
                
                # Calculate counts
                page.calculate_counts()
                
                # Generate page-level markdown (use the already extracted markdown)
                page.markdown_content = markdown_content
                
                # Update metadata counts
                metadata.total_pages = 1
                metadata.total_words = page.word_count
                metadata.total_characters = page.character_count
                
                # Create document
                document = ParsedDocument(
                    document_metadata=metadata,
                    pages=[page],
                    markdown_content=markdown_content,
                    tables=tables
                )
                
                return await self.postprocess(document)
                
        except Exception as e:
            logger.error(f"Failed to parse web page: {str(e)}")
            raise
    
    def _extract_headings_from_markdown(self, markdown: str) -> List[str]:
        """Extract headings from markdown content"""
        headings = []
        for line in markdown.split('\n'):
            line = line.strip()
            if line.startswith('#'):
                # Remove markdown heading syntax
                heading = line.lstrip('#').strip()
                if heading:
                    headings.append(heading)
        return headings  # All headings
    
    def _extract_paragraphs_from_markdown(self, markdown: str) -> List[str]:
        """Extract paragraphs from markdown content"""
        paragraphs = []
        current_paragraph = []
        
        for line in markdown.split('\n'):
            line = line.strip()
            
            # Skip headings, lists, code blocks
            if line.startswith('#') or line.startswith('-') or line.startswith('*') or line.startswith('```'):
                if current_paragraph:
                    paragraphs.append(' '.join(current_paragraph))
                    current_paragraph = []
                continue
            
            # Empty line means end of paragraph
            if not line:
                if current_paragraph:
                    paragraphs.append(' '.join(current_paragraph))
                    current_paragraph = []
            else:
                current_paragraph.append(line)
        
        # Don't forget the last paragraph
        if current_paragraph:
            paragraphs.append(' '.join(current_paragraph))
        
        return paragraphs  # All paragraphs
    
    def _extract_tables_from_html(self, html: str) -> List[ParsedTable]:
        """Extract tables from HTML content"""
        tables = []
        try:
            from bs4 import BeautifulSoup
            
            soup = BeautifulSoup(html, 'html.parser')
            html_tables = soup.find_all('table')
            
            for idx, table in enumerate(html_tables):  # All tables
                # Extract headers
                headers = []
                header_row = table.find('thead')
                if header_row:
                    headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
                else:
                    # Try first row as headers
                    first_row = table.find('tr')
                    if first_row:
                        headers = [td.get_text(strip=True) for td in first_row.find_all(['th', 'td'])]
                
                # Extract rows
                rows = []
                tbody = table.find('tbody') or table
                for tr in tbody.find_all('tr'):
                    row = [td.get_text(strip=True) for td in tr.find_all(['td', 'th'])]
                    if row and row != headers:  # Skip if it's the header row
                        rows.append(row)
                
                if headers or rows:
                    tables.append(ParsedTable(
                        headers=headers,
                        rows=rows,  # All rows
                        caption=f"Table {idx + 1}"
                    ))
                    
        except Exception as e:
            logger.debug(f"Failed to extract tables: {e}")
        
        return tables