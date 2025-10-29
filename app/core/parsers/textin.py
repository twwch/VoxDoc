"""TextIn (合合信息) PDF to Markdown API parser"""

import asyncio
import base64
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
import httpx
from datetime import datetime

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, 
    DocumentMetadata, 
    PageContent,
    FileType,
    ParsedTable,
    ParsedImage
)
from app.models.request import ParseMethod


logger = logging.getLogger(__name__)


class TextInParser(BaseParser):
    """Parser using TextIn (合合信息) PDF to Markdown API"""
    
    API_URL = "https://api.textin.com/ai/service/v1/pdf_to_markdown"
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize TextIn parser
        
        Args:
            config: Configuration with 'app_id' and 'secret_code'
        """
        super().__init__(config)
        self.app_id = config.get('app_id') if config else None
        self.secret_code = config.get('secret_code') if config else None
        self.timeout = config.get('timeout', 300) if config else 300
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return parser capabilities"""
        return ParserCapabilities(
            supports_ocr=True,
            supports_tables=True,
            supports_images=True,
            supports_formulas=True,
            supports_metadata=True,
            supported_formats=[
                FileType.PDF,
                FileType.DOC,
                FileType.DOCX,
                FileType.PPT,
                FileType.PPTX,
                FileType.XLS,
                FileType.XLSX
            ],
            max_file_size=52428800,  # 50MB limit for TextIn API
            requires_gpu=False
        )
    
    def is_available(self) -> bool:
        """
        Check if TextIn parser is available
        
        Returns:
            bool: True if API credentials are configured
        """
        return bool(self.app_id and self.secret_code)
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse document using TextIn API
        
        Args:
            file_path: Path to the file to parse
            parse_method: Method to use for parsing
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Parsed document
            
        Raises:
            Exception: If parsing fails
        """
        if not self.is_available():
            raise ValueError("TextIn parser not available: API credentials not configured")
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Validate file size
        if not self.validate_file_size(file_path):
            raise ValueError(f"File too large. Maximum size: {self.capabilities.max_file_size} bytes")
        
        # Read file content
        with open(file_path, 'rb') as f:
            file_content = f.read()
        
        # Make API request
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                headers = {
                    'Content-Type': 'application/octet-stream',
                    'x-ti-app-id': self.app_id,
                    'x-ti-secret-code': self.secret_code
                }
                
                logger.info(f"Sending file to TextIn API: {file_path.name}")
                response = await client.post(
                    self.API_URL,
                    headers=headers,
                    content=file_content
                )
                
                response.raise_for_status()
                result = response.json()
                
                if result.get('code') != 200:
                    error_msg = result.get('message', 'Unknown error')
                    raise Exception(f"TextIn API error: {error_msg}")
                
                # Parse API response
                return self._parse_response(result, file_path)
                
            except httpx.TimeoutException:
                raise Exception(f"TextIn API timeout after {self.timeout} seconds")
            except httpx.HTTPError as e:
                raise Exception(f"TextIn API HTTP error: {e}")
            except Exception as e:
                logger.error(f"TextIn API error: {e}")
                raise
    
    def _parse_response(self, response: Dict[str, Any], file_path: Path) -> ParsedDocument:
        """
        Parse TextIn API response into ParsedDocument
        
        Args:
            response: API response
            file_path: Original file path
            
        Returns:
            ParsedDocument: Parsed document
        """
        result = response.get('result', {})
        
        # Create metadata
        metadata = DocumentMetadata(
            title=file_path.stem,
            file_type=self._get_file_type(file_path),
            file_size=file_path.stat().st_size,
            creation_date=datetime.now().isoformat(),
            modification_date=datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
            total_pages=result.get('total_page_number', 0),
            language='auto',
            parser_used='TextIn'
        )
        
        # Parse pages and content
        pages = self._parse_pages(result)
        
        # Get markdown content
        markdown_content = result.get('markdown', '')
        
        # Create parsed document
        document = ParsedDocument(
            document_metadata=metadata,
            pages=pages,
            markdown_content=markdown_content,
            raw_content=markdown_content,  # Use markdown as raw content
            structured_content=self._extract_structured_content(result)
        )
        
        # Process catalog/TOC if available
        if 'catalog' in result and 'toc' in result['catalog']:
            document.document_metadata.custom_metadata = document.document_metadata.custom_metadata or {}
            document.document_metadata.custom_metadata['toc'] = self._parse_toc(result['catalog']['toc'])
        
        return document
    
    def _parse_pages(self, result: Dict[str, Any]) -> List[PageContent]:
        """
        Parse pages from API response
        
        Args:
            result: API result
            
        Returns:
            List[PageContent]: Parsed pages
        """
        pages = []
        pages_data = result.get('pages', [])
        details = result.get('detail', [])
        
        # Group details by page
        page_details = {}
        for detail in details:
            page_id = detail.get('page_id', 0)
            if page_id not in page_details:
                page_details[page_id] = []
            page_details[page_id].append(detail)
        
        for page_data in pages_data:
            page_id = page_data.get('page_id', 0)
            
            page = PageContent(
                page_number=page_id + 1  # Convert 0-based to 1-based
            )
            
            # Collect text, headings, and paragraphs
            page.headings = []
            page.paragraphs = []
            page.raw_text = ""
            
            # Process page details
            if page_id in page_details:
                for detail in page_details[page_id]:
                    self._add_detail_to_page(page, detail)
            
            # Add raw OCR results if available
            raw_ocr = page_data.get('raw_ocr', [])
            for ocr_item in raw_ocr:
                text = ocr_item.get('text', '')
                if text:
                    page.paragraphs.append(text)
                    page.raw_text += text + "\n"
            
            # Generate page-level markdown
            markdown_lines = []
            markdown_lines.append(f"## Page {page.page_number}\n")
            
            # Add headings
            for heading in page.headings:
                markdown_lines.append(f"### {heading}\n")
            
            # Add paragraphs
            for para in page.paragraphs:
                markdown_lines.append(f"{para}\n")
            
            # Add tables
            if page.tables:
                for table in page.tables:
                    markdown_lines.append("\n**Table:**\n")
                    if table.headers:
                        markdown_lines.append("| " + " | ".join(str(h) for h in table.headers) + " |")
                        markdown_lines.append("|" + " --- |" * len(table.headers))
                    for row in table.rows:
                        markdown_lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
                    markdown_lines.append("\n")
            
            # Add images
            if page.images:
                for image in page.images:
                    markdown_lines.append(f"\n![{image.alt_text or image.name}]({image.url or image.name})\n")
            
            page.markdown_content = '\n'.join(markdown_lines)
            
            pages.append(page)
        
        return pages
    
    def _add_detail_to_page(self, page: PageContent, detail: Dict[str, Any]) -> None:
        """
        Add detail item to page
        
        Args:
            page: Page to add content to
            detail: Detail item
        """
        detail_type = detail.get('type', '')
        
        if detail_type == 'table':
            table = self._parse_table(detail)
            if table:
                page.tables.append(table)
        elif detail_type == 'image':
            image = self._parse_image(detail)
            if image:
                page.images.append(image)
        elif detail_type == 'paragraph':
            self._parse_paragraph(page, detail)
        elif detail_type == 'formula':
            # Add formula as text
            formula_text = detail.get('text', '')
            if formula_text:
                page.paragraphs.append(f"Formula: {formula_text}")
    
    def _parse_table(self, detail: Dict[str, Any]) -> Optional[ParsedTable]:
        """Parse table from detail"""
        cells_data = detail.get('cells', [])
        
        if not cells_data:
            return None
        
        # Determine table dimensions
        max_row = max((cell.get('row', 0) for cell in cells_data), default=0)
        max_col = max((cell.get('col', 0) for cell in cells_data), default=0)
        
        # Create empty table
        rows = []
        for _ in range(max_row + 1):
            rows.append([''] * (max_col + 1))
        
        # Fill table cells
        for cell in cells_data:
            row = cell.get('row', 0)
            col = cell.get('col', 0)
            text = cell.get('text', '')
            
            if row <= max_row and col <= max_col:
                rows[row][col] = text
        
        return ParsedTable(
            title=detail.get('text', ''),
            headers=rows[0] if rows else [],
            rows=rows[1:] if len(rows) > 1 else []
        )
    
    def _parse_image(self, detail: Dict[str, Any]) -> Optional[ParsedImage]:
        """Parse image from detail"""
        image_url = detail.get('image_url', '')
        if not image_url:
            return None
        
        return ParsedImage(
            url=image_url,
            alt_text=detail.get('text', ''),
            base64_data=image_url if image_url.startswith('data:') else None
        )
    
    def _parse_paragraph(self, page: PageContent, detail: Dict[str, Any]) -> None:
        """Parse paragraph and add to page"""
        text = detail.get('text', '')
        if not text:
            return
        
        # Determine if it's a heading based on outline_level
        outline_level = detail.get('outline_level', -1)
        is_heading = outline_level >= 0
        
        if is_heading:
            page.headings.append(text)
        else:
            page.paragraphs.append(text)
        
        # Add to raw text
        page.raw_text = (page.raw_text or "") + text + "\n"
    
    
    def _convert_position_to_bbox(self, position: List[float]) -> Optional[List[float]]:
        """
        Convert TextIn position format to standard bbox [x1, y1, x2, y2]
        
        TextIn position format: [x1, y1, x2, y2, x3, y3, x4, y4] (4 corners)
        Standard bbox: [min_x, min_y, max_x, max_y]
        """
        if not position or len(position) < 8:
            return None
        
        xs = position[0::2]  # Get all x coordinates
        ys = position[1::2]  # Get all y coordinates
        
        return [min(xs), min(ys), max(xs), max(ys)]
    
    def _parse_toc(self, toc_data: List[List[Dict]]) -> List[Dict[str, Any]]:
        """Parse table of contents"""
        toc = []
        for items in toc_data:
            for item in items:
                toc.append({
                    'title': item.get('title', ''),
                    'level': item.get('hierarchy', 1),
                    'page': item.get('page_id', 0) + 1  # Convert to 1-based
                })
        return toc
    
    def _extract_structured_content(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Extract structured content from result"""
        structured = {
            'sections': [],
            'tables': [],
            'images': [],
            'formulas': []
        }
        
        details = result.get('detail', [])
        for detail in details:
            detail_type = detail.get('type', '')
            
            if detail_type == 'table':
                structured['tables'].append({
                    'page': detail.get('page_id', 0) + 1,
                    'text': detail.get('text', '')
                })
            elif detail_type == 'image':
                structured['images'].append({
                    'page': detail.get('page_id', 0) + 1,
                    'url': detail.get('image_url', ''),
                    'caption': detail.get('text', '')
                })
            elif detail_type == 'paragraph' and detail.get('outline_level', -1) >= 0:
                structured['sections'].append({
                    'title': detail.get('text', ''),
                    'level': detail.get('outline_level', 0),
                    'page': detail.get('page_id', 0) + 1
                })
        
        return structured
    
    def _get_file_type(self, file_path: Path) -> FileType:
        """Get file type from path"""
        ext = file_path.suffix.upper().lstrip('.')
        
        mapping = {
            'PDF': FileType.PDF,
            'DOC': FileType.DOC,
            'DOCX': FileType.DOCX,
            'PPT': FileType.PPT,
            'PPTX': FileType.PPTX,
            'XLS': FileType.XLS,
            'XLSX': FileType.XLSX
        }
        
        return mapping.get(ext, FileType.UNKNOWN)