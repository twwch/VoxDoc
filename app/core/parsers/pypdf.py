"""PyPDF parser implementation"""

import logging
from pathlib import Path
from typing import Dict, Any

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, DocumentMetadata, PageContent, FileType
)
from app.models.request import ParseMethod

logger = logging.getLogger(__name__)


class PyPDFParser(BaseParser):
    """PyPDF-based document parser (lightweight, text-focused)"""
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return PyPDF capabilities"""
        return ParserCapabilities(
            supports_ocr=False,
            supports_tables=False,
            supports_images=True,  # Can extract images but not analyze
            supports_formulas=False,
            supports_metadata=True,
            supported_formats=[FileType.PDF],
            max_file_size=52428800,  # 50MB
            requires_gpu=False
        )
    
    def is_available(self) -> bool:
        """Check if PyPDF is available"""
        try:
            import pypdf
            return True
        except ImportError:
            logger.warning("PyPDF is not installed")
            return False
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse document using PyPDF
        
        Args:
            file_path: Path to PDF file
            parse_method: Parsing method (ignored for PyPDF)
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Parsed document
        """
        if not self.is_available():
            raise ImportError("PyPDF is not installed. Install with: pip install pypdf")
        
        import pypdf
        
        logger.info(f"Parsing {file_path} with PyPDF")
        
        try:
            # Open PDF
            with open(file_path, "rb") as f:
                reader = pypdf.PdfReader(f)
                
                # Extract metadata
                metadata = self._extract_metadata(reader, file_path)
                
                # Check for Chinese fonts with wrong encoding
                has_chinese_font = False
                if reader.pages:
                    page = reader.pages[0]
                    if '/Resources' in page:
                        resources = page['/Resources']
                        if '/Font' in resources:
                            fonts = resources['/Font']
                            for font_name, font_obj in fonts.items():
                                if hasattr(font_obj, 'get_object'):
                                    try:
                                        font_dict = font_obj.get_object()
                                        if '/BaseFont' in font_dict:
                                            base_font = str(font_dict['/BaseFont'])
                                            # Check for Chinese font names
                                            chinese_font_indicators = ['黑体', '宋体', '楷体', '仿宋', 'simhei', 'simsun', 'kaiti']
                                            if any(cf in base_font.lower() for cf in chinese_font_indicators):
                                                has_chinese_font = True
                                                encoding = font_dict.get('/Encoding', '')
                                                if 'WinAnsi' in str(encoding):
                                                    logger.info(f"Detected Chinese font {base_font} with WinAnsiEncoding - will fix encoding")
                                                    kwargs['fix_chinese_encoding'] = True
                                                    break
                                    except Exception as e:
                                        logger.debug(f"Error checking font: {e}")
                
                # Extract pages
                pages = []
                for i, page in enumerate(reader.pages):
                    page_content = self._extract_page(page, i + 1, **kwargs)
                    pages.append(page_content)
                
                # Generate markdown content
                markdown_lines = []
                
                # Add title
                markdown_lines.append(f"# {metadata.title or 'PDF Document'}\n")
                
                # Add metadata
                if metadata.author:
                    markdown_lines.append(f"**Author:** {metadata.author}\n")
                if metadata.subject:
                    markdown_lines.append(f"**Subject:** {metadata.subject}\n")
                if metadata.keywords:
                    markdown_lines.append(f"**Keywords:** {metadata.keywords}\n")
                if metadata.creation_date:
                    markdown_lines.append(f"**Created:** {metadata.creation_date}\n")
                
                markdown_lines.append(f"**Total Pages:** {metadata.total_pages}\n")
                markdown_lines.append("\n---\n")
                
                # Add all pages content
                for page in pages:
                    markdown_lines.append(f"\n## Page {page.page_number}\n")
                    
                    # Add headings if available
                    if page.headings:
                        for heading in page.headings:
                            markdown_lines.append(f"### {heading}\n")
                    
                    # Add paragraphs
                    if page.paragraphs:
                        for para in page.paragraphs:
                            markdown_lines.append(f"{para}\n")
                    elif page.raw_text:
                        # If no paragraphs, add raw text
                        markdown_lines.append(f"{page.raw_text}\n")
                    
                    # Add tables if available
                    if page.tables:
                        for table in page.tables:
                            markdown_lines.append("\n**Table:**\n")
                            if table.headers:
                                markdown_lines.append("| " + " | ".join(table.headers) + " |")
                                markdown_lines.append("|" + " --- |" * len(table.headers))
                            for row in table.rows:
                                markdown_lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
                            markdown_lines.append("\n")
                
                markdown_content = '\n'.join(markdown_lines)
                
                # Create document
                document = ParsedDocument(
                    document_metadata=metadata,
                    pages=pages,
                    markdown_content=markdown_content
                )
                
                return await self.postprocess(document)
                
        except Exception as e:
            logger.error(f"PyPDF parsing failed: {str(e)}")
            raise
    
    def _extract_metadata(self, reader: Any, file_path: Path) -> DocumentMetadata:
        """Extract document metadata"""
        metadata = DocumentMetadata(
            file_type=FileType.PDF,
            file_size=file_path.stat().st_size,
            total_pages=len(reader.pages)
        )
        
        # Extract PDF metadata if available
        if reader.metadata:
            info = reader.metadata
            metadata.title = self._safe_get(info, "/Title")
            metadata.author = self._safe_get(info, "/Author")
            metadata.subject = self._safe_get(info, "/Subject")
            metadata.keywords = self._safe_get(info, "/Keywords")
            
            # Handle dates
            creation_date = self._safe_get(info, "/CreationDate")
            if creation_date:
                metadata.creation_date = str(creation_date)
            
            mod_date = self._safe_get(info, "/ModDate")
            if mod_date:
                metadata.modification_date = str(mod_date)
        
        return metadata
    
    def _fix_chinese_encoding(self, text: str) -> str:
        """
        Fix Chinese text that was incorrectly decoded with WinAnsiEncoding
        
        This handles PDFs where Chinese fonts use WinAnsiEncoding instead
        of proper CJK encoding.
        """
        # Check if text contains Latin Extended characters (common sign of misencoding)
        if any('\u00c0' <= c <= '\u00ff' for c in text):
            try:
                # Try to encode back to bytes using latin-1 and decode as GB2312/GBK
                bytes_data = text.encode('latin-1', errors='ignore')
                
                # Try different Chinese encodings
                for encoding in ['gb2312', 'gbk', 'gb18030']:
                    try:
                        fixed_text = bytes_data.decode(encoding, errors='ignore')
                        # Check if we got valid Chinese characters
                        chinese_count = sum(1 for c in fixed_text if '\u4e00' <= c <= '\u9fff')
                        if chinese_count > len(fixed_text) * 0.1:  # At least 10% Chinese chars
                            logger.info(f"Successfully fixed Chinese encoding using {encoding}")
                            return fixed_text
                    except Exception:
                        continue
                        
            except Exception as e:
                logger.debug(f"Failed to fix encoding: {e}")
        
        return text
    
    def _extract_page(self, page: Any, page_number: int, **kwargs) -> PageContent:
        """Extract content from a single page"""
        # Extract text
        text = page.extract_text()
        
        # Try to fix Chinese encoding if enabled
        if kwargs.get("fix_chinese_encoding", True):
            original_chinese = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
            if original_chinese == 0:  # No Chinese chars found
                fixed_text = self._fix_chinese_encoding(text)
                fixed_chinese = sum(1 for c in fixed_text if '\u4e00' <= c <= '\u9fff')
                if fixed_chinese > original_chinese:
                    logger.info(f"Fixed Chinese encoding on page {page_number}: {original_chinese} -> {fixed_chinese} chars")
                    text = fixed_text
        
        page_content = PageContent(
            page_number=page_number,
            raw_text=text
        )
        
        # Simple paragraph detection (split by double newlines)
        if text:
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            
            for para in paragraphs:
                # Simple heading detection (short lines, possibly uppercase)
                if len(para) < 100 and (para.isupper() or para.count("\n") == 0):
                    page_content.headings.append(para)
                else:
                    page_content.paragraphs.append(para)
        
        # Extract images if requested
        if kwargs.get("include_images", True):
            try:
                if hasattr(page, "images"):
                    for img_obj in page.images:
                        # PyPDF image extraction is basic
                        # Just note that images exist
                        from app.models.document import ParsedImage
                        image = ParsedImage(
                            name=f"image_p{page_number}_{len(page_content.images)+1}",
                            mime_type="image/jpeg"
                        )
                        page_content.images.append(image)
            except Exception as e:
                logger.debug(f"Could not extract images from page {page_number}: {e}")
        
        # Calculate counts
        page_content.calculate_counts()
        
        # Generate page-level markdown
        markdown_lines = []
        markdown_lines.append(f"## Page {page_number}\n")
        
        # Add headings if available
        if page_content.headings:
            for heading in page_content.headings:
                markdown_lines.append(f"### {heading}\n")
        
        # Add paragraphs or raw text
        if page_content.paragraphs:
            for para in page_content.paragraphs:
                markdown_lines.append(f"{para}\n")
        elif page_content.raw_text:
            markdown_lines.append(f"{page_content.raw_text}\n")
        
        # Add tables if available
        if page_content.tables:
            for table in page_content.tables:
                markdown_lines.append("\n**Table:**\n")
                if table.headers:
                    markdown_lines.append("| " + " | ".join(str(h) for h in table.headers) + " |")
                    markdown_lines.append("|" + " --- |" * len(table.headers))
                for row in table.rows:
                    markdown_lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
                markdown_lines.append("\n")
        
        # Add images if available
        if page_content.images:
            for image in page_content.images:
                markdown_lines.append(f"\n![{image.alt_text or image.name}]({image.url or image.name})\n")
        
        page_content.markdown_content = '\n'.join(markdown_lines)
        
        return page_content
    
    def _safe_get(self, info: Dict, key: str, default: Any = None) -> Any:
        """Safely get value from PDF info dict"""
        try:
            value = info.get(key, default)
            if value and hasattr(value, "decode"):
                return value.decode("utf-8", errors="ignore")
            return value
        except Exception:
            return default