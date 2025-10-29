"""MinerU parser implementation"""

import json
import logging
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Optional

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, DocumentMetadata, PageContent,
    ParsedTable, ParsedImage, FileType
)
from app.models.request import ParseMethod

logger = logging.getLogger(__name__)


class MinerUParser(BaseParser):
    """MinerU-based document parser"""
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return MinerU capabilities"""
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
                FileType.PNG,
                FileType.JPG,
                FileType.JPEG,
                FileType.GIF,
                FileType.BMP
            ],
            max_file_size=209715200,  # 200MB
            requires_gpu=False  # Can use GPU but not required
        )
    
    def is_available(self) -> bool:
        """Check if MinerU is available"""
        try:
            from magic_pdf.tools.common import do_parse
            from magic_pdf.data.dataset import PymuDocDataset
            return True
        except (ImportError, FileNotFoundError) as e:
            logger.warning(f"MinerU is not available: {e}")
            return False
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse document using MinerU
        
        Args:
            file_path: Path to PDF file
            parse_method: Parsing method (auto, ocr, text)
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Parsed document
        """
        if not self.is_available():
            raise ImportError("MinerU is not installed or not configured properly")
        
        from magic_pdf.tools.common import do_parse
        from magic_pdf.data.dataset import PymuDocDataset
        
        # Create temporary output directory
        temp_dir = tempfile.mkdtemp(prefix="mineru_")
        output_dir = Path(temp_dir)
        
        try:
            # Check if file is an image and auto-switch to OCR mode
            image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.tif', '.webp'}
            if file_path.suffix.lower() in image_extensions:
                # For image files, always use OCR mode regardless of user setting
                if parse_method != ParseMethod.OCR:
                    logger.info(f"Auto-switching to OCR mode for image file: {file_path}")
                    parse_method = ParseMethod.OCR
            
            # Configure parsing method
            method_map = {
                ParseMethod.AUTO: "auto",
                ParseMethod.OCR: "ocr", 
                ParseMethod.TEXT: "txt",
                ParseMethod.HYBRID: "auto"
            }
            
            parse_method_str = method_map.get(parse_method, "auto")
            
            logger.info(f"Parsing {file_path} with MinerU using method: {parse_method_str}")
            
            # Read PDF bytes
            with open(file_path, 'rb') as f:
                pdf_bytes = f.read()
            
            # Create dataset from PDF bytes
            dataset = PymuDocDataset(pdf_bytes)
            
            # Parse the document using the common do_parse function
            # This uses the official MinerU parsing pipeline
            do_parse(
                output_dir=str(output_dir),
                pdf_file_name=file_path.stem,
                pdf_bytes_or_dataset=dataset,
                model_list=[],  # Empty list lets MinerU choose models automatically
                parse_method=parse_method_str,
                debug_able=False,
                f_dump_md=True,  # Generate markdown
                f_dump_content_list=True,  # Generate content list JSON
                f_dump_middle_json=True,  # Generate middle JSON for page details
                f_dump_model_json=False,  # Don't need model output
                f_dump_orig_pdf=False,  # Don't copy original PDF
                f_draw_span_bbox=False,  # Don't draw debug PDFs
                f_draw_layout_bbox=False
            )
            
            # Read the generated outputs
            document = self._read_outputs(output_dir, file_path)
            
            # Apply filters based on kwargs
            if not kwargs.get("include_images", True):
                for page in document.pages:
                    page.images = []
            
            if not kwargs.get("include_tables", True):
                for page in document.pages:
                    page.tables = []
            
            return await self.postprocess(document)
            
        except Exception as e:
            logger.error(f"MinerU parsing failed: {str(e)}")
            raise
        finally:
            # Cleanup temporary directory
            if output_dir.exists():
                try:
                    shutil.rmtree(output_dir)
                except Exception as e:
                    logger.warning(f"Failed to cleanup temp directory: {e}")
    
    def _read_outputs(self, output_dir: Path, file_path: Path) -> ParsedDocument:
        """Read MinerU output files and convert to ParsedDocument"""
        
        # Find the method directory (auto, ocr, or txt)
        method_dirs = list(output_dir.glob(f"{file_path.stem}/*"))
        if not method_dirs:
            raise ValueError(f"No output found in {output_dir}")
        
        method_dir = method_dirs[0]  # Use the first (and should be only) method dir
        
        # Read markdown file
        md_file = method_dir / f"{file_path.stem}.md"
        markdown_content = ""
        if md_file.exists():
            with open(md_file, 'r', encoding='utf-8') as f:
                markdown_content = f.read()
        
        # Read content list JSON
        content_list_file = method_dir / f"{file_path.stem}_content_list.json"
        content_list = {}
        if content_list_file.exists():
            with open(content_list_file, 'r', encoding='utf-8') as f:
                content_list = json.load(f)
        
        # Read middle JSON for detailed page info
        middle_json_file = method_dir / f"{file_path.stem}_middle.json"
        middle_json = {}
        if middle_json_file.exists():
            with open(middle_json_file, 'r', encoding='utf-8') as f:
                middle_json = json.load(f)
        
        # Convert to ParsedDocument
        return self._convert_to_document(content_list, middle_json, markdown_content, file_path)
    
    def _convert_to_document(self, content_list: Dict, middle_json: Dict, markdown_content: str, file_path: Path) -> ParsedDocument:
        """Convert MinerU outputs to ParsedDocument"""
        
        # Create metadata
        metadata = DocumentMetadata(
            file_type=FileType.PDF,
            file_size=file_path.stat().st_size if file_path.exists() else None
        )
        
        # Process pages from middle_json
        pages = []
        all_tables = []
        all_images = []
        
        # Extract pdf_info from middle_json
        pdf_info = middle_json.get("pdf_info", []) if isinstance(middle_json, dict) else middle_json
        if not isinstance(pdf_info, list):
            pdf_info = []
        
        # Process each page from pdf_info
        for page_idx, page_data in enumerate(pdf_info):
            page = self._process_page_data(page_idx, page_data)
            pages.append(page)
            all_tables.extend(page.tables)
            all_images.extend(page.images)
        
        metadata.total_pages = len(pages)
        
        # Apply Chinese encoding fix to markdown content if needed
        if markdown_content:
            original_chinese = sum(1 for c in markdown_content if '\u4e00' <= c <= '\u9fff')
            if original_chinese == 0 and any('\u00c0' <= c <= '\u00ff' for c in markdown_content):
                fixed_markdown = self._fix_chinese_encoding(markdown_content)
                fixed_chinese = sum(1 for c in fixed_markdown if '\u4e00' <= c <= '\u9fff')
                if fixed_chinese > original_chinese:
                    logger.info(f"Fixed Chinese encoding in markdown: {original_chinese} -> {fixed_chinese} chars")
                    markdown_content = fixed_markdown
        
        # Create document
        document = ParsedDocument(
            document_metadata=metadata,
            pages=pages,
            markdown_content=markdown_content,
            tables=all_tables,
            images=all_images
        )
        
        # If no markdown content from file, generate it from pages
        if not document.markdown_content:
            document.markdown_content = document.to_markdown()
        
        return document
    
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
    
    def _process_page_data(self, page_idx: int, page_data: Dict) -> PageContent:
        """Process page data from MinerU middle JSON"""
        
        page = PageContent(
            page_number=page_idx + 1  # Convert 0-based to 1-based
        )
        
        # Process para_blocks which contain the extracted content
        para_blocks = page_data.get("para_blocks", [])
        text_parts = []
        
        for block in para_blocks:
            block_type = block.get("type", "")
            
            # Extract text from lines and spans
            block_text = ""
            lines = block.get("lines", [])
            for line in lines:
                spans = line.get("spans", [])
                for span in spans:
                    content = span.get("content", "")
                    if content:
                        # Check if content needs Chinese encoding fix
                        original_chinese = sum(1 for c in content if '\u4e00' <= c <= '\u9fff')
                        if original_chinese == 0 and any('\u00c0' <= c <= '\u00ff' for c in content):
                            fixed_content = self._fix_chinese_encoding(content)
                            fixed_chinese = sum(1 for c in fixed_content if '\u4e00' <= c <= '\u9fff')
                            if fixed_chinese > original_chinese:
                                logger.debug(f"Fixed Chinese encoding in span: {original_chinese} -> {fixed_chinese} chars")
                                content = fixed_content
                        block_text += content + " "
            
            block_text = block_text.strip()
            if not block_text:
                continue
            
            text_parts.append(block_text)
            
            # Classify content by type
            if block_type in ["title", "heading", "header"]:
                page.headings.append(block_text)
            elif block_type == "table":
                # Extract table data if available
                table = self._extract_table_from_block(block)
                if table:
                    page.tables.append(table)
            elif block_type == "image":
                # Extract image data if available
                image = self._extract_image_from_block(block)
                if image:
                    page.images.append(image)
            elif block_type in ["list", "list_item"]:
                page.lists.append(block_text)
            else:
                # Default to paragraph
                page.paragraphs.append(block_text)
        
        # Process images from page_data
        images = page_data.get("images", [])
        for img_data in images:
            image = ParsedImage(
                name=img_data.get("name", ""),
                alt_text=img_data.get("alt", ""),
                url=img_data.get("path", ""),
                mime_type=img_data.get("type", "image/png")
            )
            page.images.append(image)
        
        # Process tables from page_data
        tables = page_data.get("tables", [])
        for table_data in tables:
            table = self._extract_table_data(table_data)
            if table:
                page.tables.append(table)
        
        # Set raw text
        raw_text = "\n".join(text_parts)
        
        # Apply Chinese encoding fix to the entire page text if needed
        original_chinese = sum(1 for c in raw_text if '\u4e00' <= c <= '\u9fff')
        if original_chinese == 0 and any('\u00c0' <= c <= '\u00ff' for c in raw_text):
            fixed_text = self._fix_chinese_encoding(raw_text)
            fixed_chinese = sum(1 for c in fixed_text if '\u4e00' <= c <= '\u9fff')
            if fixed_chinese > original_chinese:
                logger.info(f"Fixed Chinese encoding for page {page.page_number}: {original_chinese} -> {fixed_chinese} chars")
                raw_text = fixed_text
                # Re-process the fixed text into paragraphs and headings
                page.paragraphs = [p.strip() for p in fixed_text.split('\n\n') if p.strip()]
                page.headings = [h for h in page.paragraphs if len(h) < 100 and not h.endswith('.')]
        
        page.raw_text = raw_text
        
        # Calculate counts
        page.calculate_counts()
        
        # Generate page-level markdown
        page.markdown_content = self._generate_page_markdown(page)
        
        return page
    
    def _extract_table_from_block(self, block: Dict) -> Optional[ParsedTable]:
        """Extract table from block if available"""
        # MinerU may store table data differently
        # This is a placeholder for table extraction logic
        return None
    
    def _extract_image_from_block(self, block: Dict) -> Optional[ParsedImage]:
        """Extract image from block if available"""
        # MinerU may store image data differently
        # This is a placeholder for image extraction logic
        return None
    
    def _extract_table_from_item(self, item: Dict) -> Optional[ParsedTable]:
        """Extract table from content item"""
        # Check if item has table data
        if "table_data" in item:
            return self._extract_table_data(item["table_data"])
        
        # Check if item has cells (for table detection)
        if "cells" in item:
            return self._parse_table_from_cells(item["cells"])
        
        # Check if item has rows
        if "rows" in item:
            rows = item["rows"]
            if rows and isinstance(rows, list):
                # Extract headers from first row if exists
                headers = rows[0] if rows else []
                data_rows = rows[1:] if len(rows) > 1 else []
                return ParsedTable(
                    title=item.get("title", ""),
                    headers=headers if isinstance(headers, list) else [],
                    rows=data_rows
                )
        
        # Try to parse from text if it looks like a table
        text = item.get("text", "")
        if text and "|" in text:
            return self._parse_table_from_text(text)
        
        return None
    
    def _extract_image_from_item(self, item: Dict) -> Optional[ParsedImage]:
        """Extract image from content item"""
        # Check various possible image data fields
        image_path = item.get("image_path") or item.get("img_path") or item.get("path")
        image_url = item.get("image_url") or item.get("url")
        image_data = item.get("image_data") or item.get("data")
        
        if image_path or image_url or image_data:
            return ParsedImage(
                name=item.get("name") or item.get("caption") or "image",
                alt_text=item.get("alt_text") or item.get("caption") or item.get("text", ""),
                url=image_url,
                base64_data=image_data if isinstance(image_data, str) else None,
                data=image_data if isinstance(image_data, bytes) else None
            )
        
        return None
    
    def _parse_table_from_cells(self, cells: list) -> Optional[ParsedTable]:
        """Parse table from cell data"""
        if not cells:
            return None
        
        # Organize cells by row and column
        rows_dict = {}
        for cell in cells:
            row_idx = cell.get("row", 0)
            col_idx = cell.get("col", 0)
            text = cell.get("text", "")
            
            if row_idx not in rows_dict:
                rows_dict[row_idx] = {}
            rows_dict[row_idx][col_idx] = text
        
        # Convert to list of rows
        if rows_dict:
            max_row = max(rows_dict.keys())
            max_col = max(max(row.keys()) for row in rows_dict.values() if row)
            
            rows = []
            for i in range(max_row + 1):
                row = []
                for j in range(max_col + 1):
                    row.append(rows_dict.get(i, {}).get(j, ""))
                rows.append(row)
            
            # First row as headers
            headers = rows[0] if rows else []
            data_rows = rows[1:] if len(rows) > 1 else []
            
            return ParsedTable(
                headers=headers,
                rows=data_rows
            )
        
        return None
    
    def _generate_page_markdown(self, page: PageContent) -> str:
        """Generate markdown content for a page"""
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
        
        return '\n'.join(markdown_lines)
    
    def _parse_table_from_text(self, text: str) -> Optional[ParsedTable]:
        """Parse table from markdown-like text"""
        lines = text.strip().split('\n')
        if len(lines) < 2:
            return None
        
        rows = []
        for line in lines:
            # Skip separator lines (like |---|---|)
            if set(line.strip().replace('|', '').replace('-', '').replace(' ', '')) == set():
                continue
            # Parse cells from pipe-delimited line
            if '|' in line:
                cells = [cell.strip() for cell in line.split('|')]
                # Remove empty first/last cells from | start/end
                if cells and not cells[0]:
                    cells = cells[1:]
                if cells and not cells[-1]:
                    cells = cells[:-1]
                if cells:
                    rows.append(cells)
        
        if rows:
            return ParsedTable(
                headers=rows[0] if rows else [],
                rows=rows[1:] if len(rows) > 1 else []
            )
        
        return None
    
    def _extract_table_data(self, table_data: Dict) -> Optional[ParsedTable]:
        """Extract table from table data"""
        return ParsedTable(
            title=table_data.get("title", ""),
            headers=table_data.get("headers", []),
            rows=table_data.get("rows", [])
        )
    
    def _process_page_content(self, page_no: int, items: list) -> PageContent:
        """Process page content from MinerU middle JSON"""
        
        page = PageContent(
            page_number=page_no
        )
        
        # Collect text and classify content
        text_parts = []
        
        for item in items:
            item_type = item.get("type", "")
            
            # Get text content from various fields
            text = ""
            if "text" in item:
                text = item["text"]
            elif "content" in item:
                text = item["content"]
            
            if not text:
                continue
            
            text_parts.append(text)
            
            # Classify content by type
            if item_type in ["title", "heading", "header"]:
                page.headings.append(text)
            elif item_type == "table":
                # Extract table data if available
                table = self._extract_table_from_item(item)
                if table:
                    page.tables.append(table)
            elif item_type == "image":
                # Extract image data if available
                image = self._extract_image_from_item(item)
                if image:
                    page.images.append(image)
            elif item_type in ["list", "list_item"]:
                page.lists.append(text)
            else:
                # Default to paragraph
                page.paragraphs.append(text)
        
        # Set raw text
        raw_text = "\n".join(text_parts)
        
        # Apply Chinese encoding fix to the entire page text if needed
        original_chinese = sum(1 for c in raw_text if '\u4e00' <= c <= '\u9fff')
        if original_chinese == 0 and any('\u00c0' <= c <= '\u00ff' for c in raw_text):
            fixed_text = self._fix_chinese_encoding(raw_text)
            fixed_chinese = sum(1 for c in fixed_text if '\u4e00' <= c <= '\u9fff')
            if fixed_chinese > original_chinese:
                logger.info(f"Fixed Chinese encoding for page {page.page_number}: {original_chinese} -> {fixed_chinese} chars")
                raw_text = fixed_text
                # Re-process the fixed text into paragraphs and headings
                page.paragraphs = [p.strip() for p in fixed_text.split('\n\n') if p.strip()]
                page.headings = [h for h in page.paragraphs if len(h) < 100 and not h.endswith('.')]
        
        page.raw_text = raw_text
        
        # Calculate counts
        page.calculate_counts()
        
        # Generate page-level markdown
        page.markdown_content = self._generate_page_markdown(page)
        
        return page