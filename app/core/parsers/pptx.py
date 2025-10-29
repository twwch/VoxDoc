"""PPTX/PPT parser implementation for Microsoft PowerPoint presentations"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
import tempfile
import subprocess

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, DocumentMetadata, PageContent, FileType
)
from app.models.request import ParseMethod

logger = logging.getLogger(__name__)


class PptxParser(BaseParser):
    """Parser for Microsoft PowerPoint presentations (PPTX and PPT)"""
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize PPTX parser"""
        super().__init__(config)
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return PPTX parser capabilities"""
        return ParserCapabilities(
            supports_ocr=False,
            supports_tables=True,
            supports_images=True,
            supports_formulas=False,
            supports_metadata=True,
            supported_formats=[FileType.PPTX, FileType.PPT],
            max_file_size=209715200,  # 200MB
            requires_gpu=False
        )
    
    def is_available(self) -> bool:
        """Check if python-pptx is available"""
        try:
            import pptx
            return True
        except ImportError:
            logger.warning("python-pptx is not installed")
            return False
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse PPTX/PPT file
        
        Args:
            file_path: Path to PowerPoint presentation
            parse_method: Parsing method (not used for PPTX)
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Parsed document with content
        """
        if not self.is_available():
            raise ImportError("python-pptx is not installed. Install with: pip install python-pptx")
        
        import pptx
        
        logger.info(f"Parsing PowerPoint presentation: {file_path}")
        
        try:
            # Handle PPT files by converting to PPTX first
            if file_path.suffix.lower() == '.ppt':
                file_path = await self._convert_ppt_to_pptx(file_path)
            
            # Open PPTX presentation
            prs = pptx.Presentation(file_path)
            
            # Extract metadata
            metadata = self._extract_metadata(prs, file_path)
            
            # Extract slides as pages
            pages = []
            all_headings = []
            all_text = []
            
            for slide_idx, slide in enumerate(prs.slides, 1):
                page_content = self._extract_slide_content(slide, slide_idx)
                pages.append(page_content)
                
                # Collect all headings and text
                all_headings.extend(page_content.headings)
                all_text.append(page_content.raw_text)
            
            # Update metadata
            metadata.total_pages = len(pages)
            metadata.total_words = sum(p.word_count for p in pages if p.word_count)
            metadata.total_characters = sum(p.character_count for p in pages if p.character_count)
            
            # Generate markdown content
            markdown_lines = []
            if metadata.title:
                markdown_lines.append(f"# {metadata.title}\n")
            if metadata.author:
                markdown_lines.append(f"**Author:** {metadata.author}\n")
            markdown_lines.append(f"**Total Slides:** {len(pages)}\n")
            markdown_lines.append("\n---\n")
            
            # Add slide summaries
            for page in pages:  # All slides
                markdown_lines.append(f"\n## Slide {page.page_number}\n")
                if page.headings:
                    for heading in page.headings:  # All headings
                        markdown_lines.append(f"### {heading}\n")
                if page.paragraphs:
                    for para in page.paragraphs:  # All paragraphs
                        markdown_lines.append(f"{para}\n")
            
            markdown_content = '\n'.join(markdown_lines)
            
            # Create document
            document = ParsedDocument(
                document_metadata=metadata,
                pages=pages,
                markdown_content=markdown_content
            )
            
            return await self.postprocess(document)
            
        except Exception as e:
            logger.error(f"Failed to parse PowerPoint presentation: {str(e)}")
            raise
    
    async def _convert_ppt_to_pptx(self, ppt_path: Path) -> Path:
        """Convert PPT to PPTX using LibreOffice or similar"""
        try:
            # Create temp directory for conversion
            temp_dir = tempfile.mkdtemp(prefix="ppt_convert_")
            output_path = Path(temp_dir) / f"{ppt_path.stem}.pptx"
            
            # Try using LibreOffice/soffice for conversion
            cmd = [
                "soffice",
                "--headless",
                "--convert-to", "pptx",
                "--outdir", temp_dir,
                str(ppt_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0 and output_path.exists():
                logger.info(f"Successfully converted PPT to PPTX: {output_path}")
                return output_path
            else:
                logger.warning(f"Failed to convert PPT to PPTX, will try to parse as-is")
                return ppt_path
                
        except Exception as e:
            logger.warning(f"PPT conversion failed: {e}, attempting direct parse")
            return ppt_path
    
    def _extract_metadata(self, prs: Any, file_path: Path) -> DocumentMetadata:
        """Extract metadata from PowerPoint presentation"""
        metadata = DocumentMetadata(
            file_type=FileType.PPTX if file_path.suffix.lower() == '.pptx' else FileType.PPT,
            file_size=file_path.stat().st_size if file_path.exists() else None,
            parser_used="python-pptx"
        )
        
        # Extract core properties
        try:
            core_props = prs.core_properties
            metadata.title = core_props.title or file_path.stem
            metadata.author = core_props.author
            metadata.subject = core_props.subject
            metadata.keywords = core_props.keywords
            metadata.creation_date = str(core_props.created) if core_props.created else None
            metadata.modification_date = str(core_props.modified) if core_props.modified else None
        except Exception as e:
            logger.debug(f"Failed to extract metadata: {e}")
            metadata.title = file_path.stem
        
        # Count slides
        metadata.total_pages = len(prs.slides)
        
        return metadata
    
    def _extract_slide_content(self, slide: Any, slide_num: int) -> PageContent:
        """Extract content from a single slide"""
        page = PageContent(page_number=slide_num)
        
        text_parts = []
        headings = []
        paragraphs = []
        lists = []
        
        # Extract text from shapes
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            
            for paragraph in shape.text_frame.paragraphs:
                text = paragraph.text.strip()
                if not text:
                    continue
                
                text_parts.append(text)
                
                # Try to identify content type
                if shape.name and 'title' in shape.name.lower():
                    headings.append(text)
                elif paragraph.level > 0:  # Bullet points
                    lists.append(text)
                else:
                    paragraphs.append(text)
        
        # Extract text from tables
        for shape in slide.shapes:
            if shape.has_table:
                table_text = self._extract_table_text(shape.table)
                if table_text:
                    text_parts.append(table_text)
                    paragraphs.append(table_text)
        
        # Extract notes
        if slide.has_notes_slide:
            notes_text = slide.notes_slide.notes_text_frame.text.strip()
            if notes_text:
                text_parts.append(f"[Notes: {notes_text}]")
                paragraphs.append(f"[Notes: {notes_text}]")
        
        # Set page content
        page.raw_text = '\n'.join(text_parts)
        page.headings = headings
        page.paragraphs = paragraphs
        page.lists = lists
        
        # Calculate counts
        page.calculate_counts()
        
        # Generate page-level markdown
        markdown_lines = []
        markdown_lines.append(f"## Slide {slide_number}\n")
        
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
        
        return page
    
    def _extract_table_text(self, table: Any) -> str:
        """Extract text from a PowerPoint table"""
        try:
            table_text = []
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    row_text.append(cell_text)
                table_text.append(' | '.join(row_text))
            return '\n'.join(table_text)
        except Exception as e:
            logger.debug(f"Failed to extract table: {e}")
            return ""