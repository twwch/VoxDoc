"""DOCX/DOC parser implementation for Microsoft Word documents"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
import tempfile
import subprocess

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, DocumentMetadata, PageContent, 
    ParsedTable, FileType
)
from app.models.request import ParseMethod

logger = logging.getLogger(__name__)


class DocxParser(BaseParser):
    """Parser for Microsoft Word documents (DOCX and DOC)"""
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize DOCX parser"""
        super().__init__(config)
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return DOCX parser capabilities"""
        return ParserCapabilities(
            supports_ocr=False,
            supports_tables=True,
            supports_images=True,
            supports_formulas=False,
            supports_metadata=True,
            supported_formats=[FileType.DOCX, FileType.DOC],
            max_file_size=104857600,  # 100MB
            requires_gpu=False
        )
    
    def is_available(self) -> bool:
        """Check if python-docx is available"""
        try:
            import docx
            return True
        except ImportError:
            logger.warning("python-docx is not installed")
            return False
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse DOCX/DOC file
        
        Args:
            file_path: Path to Word document
            parse_method: Parsing method (not used for DOCX)
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Parsed document with content
        """
        if not self.is_available():
            raise ImportError("python-docx is not installed. Install with: pip install python-docx")
        
        import docx
        
        logger.info(f"Parsing Word document: {file_path}")
        
        try:
            # Handle DOC files by converting to DOCX first
            if file_path.suffix.lower() == '.doc':
                file_path = await self._convert_doc_to_docx(file_path)
            
            # Open DOCX document
            doc = docx.Document(file_path)
            
            # Extract metadata
            metadata = self._extract_metadata(doc, file_path)
            
            # Extract content
            pages = []
            all_paragraphs = []
            all_headings = []
            all_tables = []
            all_lists = []
            
            # Process paragraphs
            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue
                
                # Check if it's a heading
                if para.style and para.style.name:
                    style_name = para.style.name.lower()
                    if 'heading' in style_name or 'title' in style_name:
                        all_headings.append(text)
                    elif 'list' in style_name:
                        all_lists.append(text)
                    else:
                        all_paragraphs.append(text)
                else:
                    all_paragraphs.append(text)
            
            # Process tables
            for table_idx, table in enumerate(doc.tables):
                parsed_table = self._extract_table(table, table_idx)
                if parsed_table:
                    all_tables.append(parsed_table)
            
            # Create a single page with all content (Word docs don't have pages in the same way PDFs do)
            page = PageContent(
                page_number=1,
                raw_text='\n\n'.join(all_paragraphs),
                headings=all_headings,
                paragraphs=all_paragraphs,
                tables=all_tables,
                lists=all_lists
            )
            
            # Calculate counts
            page.calculate_counts()
            
            # Generate page-level markdown
            markdown_lines = []
            markdown_lines.append("## Document Content\n")
            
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
            
            page.markdown_content = '\n'.join(markdown_lines)
            
            pages.append(page)
            
            # Update metadata
            metadata.total_pages = 1  # Word docs are treated as single page
            metadata.total_words = page.word_count
            metadata.total_characters = page.character_count
            
            # Generate markdown content
            markdown_lines = []
            if metadata.title:
                markdown_lines.append(f"# {metadata.title}\n")
            if metadata.author:
                markdown_lines.append(f"**Author:** {metadata.author}\n")
            if metadata.creation_date:
                markdown_lines.append(f"**Created:** {metadata.creation_date}\n")
            markdown_lines.append("\n---\n")
            
            # Add headings and content
            for heading in all_headings:  # All headings
                markdown_lines.append(f"\n## {heading}\n")
            
            # Add paragraphs
            for para in all_paragraphs:  # All paragraphs
                markdown_lines.append(f"\n{para}\n")
            
            # Add table summary
            if all_tables:
                markdown_lines.append(f"\n*Document contains {len(all_tables)} table(s)*\n")
            
            markdown_content = '\n'.join(markdown_lines)
            
            # Create document
            document = ParsedDocument(
                document_metadata=metadata,
                pages=pages,
                markdown_content=markdown_content,
                tables=all_tables
            )
            
            return await self.postprocess(document)
            
        except Exception as e:
            logger.error(f"Failed to parse Word document: {str(e)}")
            raise
    
    async def _convert_doc_to_docx(self, doc_path: Path) -> Path:
        """Convert DOC to DOCX using LibreOffice or similar"""
        try:
            # Create temp directory for conversion
            temp_dir = tempfile.mkdtemp(prefix="doc_convert_")
            output_path = Path(temp_dir) / f"{doc_path.stem}.docx"
            
            # Try using LibreOffice/soffice for conversion
            cmd = [
                "soffice",
                "--headless",
                "--convert-to", "docx",
                "--outdir", temp_dir,
                str(doc_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0 and output_path.exists():
                logger.info(f"Successfully converted DOC to DOCX: {output_path}")
                return output_path
            else:
                logger.warning(f"Failed to convert DOC to DOCX, will try to parse as-is")
                return doc_path
                
        except Exception as e:
            logger.warning(f"DOC conversion failed: {e}, attempting direct parse")
            return doc_path
    
    def _extract_metadata(self, doc: Any, file_path: Path) -> DocumentMetadata:
        """Extract metadata from Word document"""
        metadata = DocumentMetadata(
            file_type=FileType.DOCX if file_path.suffix.lower() == '.docx' else FileType.DOC,
            file_size=file_path.stat().st_size if file_path.exists() else None,
            parser_used="python-docx"
        )
        
        # Extract core properties
        try:
            core_props = doc.core_properties
            metadata.title = core_props.title or file_path.stem
            metadata.author = core_props.author
            metadata.subject = core_props.subject
            metadata.keywords = core_props.keywords
            metadata.creation_date = str(core_props.created) if core_props.created else None
            metadata.modification_date = str(core_props.modified) if core_props.modified else None
        except Exception as e:
            logger.debug(f"Failed to extract metadata: {e}")
            metadata.title = file_path.stem
        
        return metadata
    
    def _extract_table(self, table: Any, table_idx: int) -> Optional[ParsedTable]:
        """Extract table from Word document"""
        try:
            headers = []
            rows = []
            
            # Process table rows
            for row_idx, row in enumerate(table.rows):
                row_data = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    row_data.append(cell_text)
                
                if row_idx == 0:
                    # First row as headers
                    headers = row_data
                else:
                    rows.append(row_data)
            
            if headers or rows:
                return ParsedTable(
                    headers=headers,
                    rows=rows,
                    caption=f"Table {table_idx + 1}"
                )
            
        except Exception as e:
            logger.debug(f"Failed to extract table {table_idx}: {e}")
        
        return None