"""Excel/CSV parser implementation for spreadsheet files"""

import logging
import csv
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
import io

from app.core.parsers.base import BaseParser, ParserCapabilities
from app.models.document import (
    ParsedDocument, DocumentMetadata, PageContent, 
    ParsedTable, FileType
)
from app.models.request import ParseMethod

logger = logging.getLogger(__name__)


class ExcelParser(BaseParser):
    """Parser for Excel and CSV files"""
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize Excel parser"""
        super().__init__(config)
        # Remove row/column limits for complete parsing
        self.max_rows = None  # No limit
        self.max_cols = None  # No limit
    
    @property
    def capabilities(self) -> ParserCapabilities:
        """Return Excel parser capabilities"""
        return ParserCapabilities(
            supports_ocr=False,
            supports_tables=True,
            supports_images=False,
            supports_formulas=True,
            supports_metadata=True,
            supported_formats=[
                FileType.XLSX, FileType.XLS, FileType.CSV
            ],
            max_file_size=52428800,  # 50MB
            requires_gpu=False
        )
    
    def is_available(self) -> bool:
        """Check if required libraries are available"""
        try:
            import pandas as pd
            import openpyxl
            return True
        except ImportError:
            logger.warning("pandas or openpyxl is not installed")
            return False
    
    async def parse(
        self,
        file_path: Path,
        parse_method: ParseMethod = ParseMethod.AUTO,
        **kwargs
    ) -> ParsedDocument:
        """
        Parse Excel/CSV file
        
        Args:
            file_path: Path to spreadsheet file
            parse_method: Parsing method (not used for Excel)
            **kwargs: Additional options
            
        Returns:
            ParsedDocument: Parsed document with content
        """
        if not self.is_available():
            raise ImportError("pandas and openpyxl are required. Install with: pip install pandas openpyxl")
        
        import pandas as pd
        
        logger.info(f"Parsing spreadsheet: {file_path}")
        
        try:
            file_type = self._get_file_type(file_path)
            
            # Read the file based on type
            if file_type == FileType.CSV:
                sheets = await self._parse_csv(file_path)
            else:
                sheets = await self._parse_excel(file_path)
            
            # Extract metadata
            metadata = DocumentMetadata(
                file_type=file_type,
                file_size=file_path.stat().st_size if file_path.exists() else None,
                parser_used="pandas",
                title=file_path.stem
            )
            
            # Convert sheets to pages
            pages = []
            all_tables = []
            total_rows = 0
            total_cells = 0
            
            for sheet_name, df in sheets.items():
                page = self._create_page_from_dataframe(
                    df, 
                    page_num=len(pages) + 1,
                    sheet_name=sheet_name
                )
                pages.append(page)
                
                # Create table from dataframe
                table = self._dataframe_to_table(df, sheet_name)
                if table:
                    all_tables.append(table)
                
                # Count statistics
                total_rows += len(df)
                total_cells += df.size
            
            # Update metadata
            metadata.total_pages = len(pages)
            metadata.total_words = sum(p.word_count for p in pages if p.word_count)
            metadata.total_characters = sum(p.character_count for p in pages if p.character_count)
            
            # Add custom metadata for spreadsheets
            metadata.custom_metadata = {
                "total_sheets": len(sheets),
                "total_rows": total_rows,
                "total_cells": total_cells,
                "sheet_names": list(sheets.keys())
            }
            
            # Generate markdown content
            markdown_lines = [f"# {metadata.title}\n"]
            markdown_lines.append(f"**Type:** {file_type.value}\n")
            markdown_lines.append(f"**Sheets:** {len(sheets)}\n")
            markdown_lines.append(f"**Total Rows:** {total_rows}\n")
            markdown_lines.append(f"**Total Cells:** {total_cells}\n")
            markdown_lines.append("\n---\n")
            
            # Add sheet summaries
            for sheet_name, df in sheets.items():  # All sheets
                markdown_lines.append(f"\n## Sheet: {sheet_name}\n")
                markdown_lines.append(f"**Dimensions:** {len(df)} rows × {len(df.columns)} columns\n")
                
                # Add column names
                markdown_lines.append(f"**Columns:** {', '.join(map(str, df.columns))}")
                markdown_lines.append("\n")
                
                # Add sample data
                if not df.empty:
                    markdown_lines.append("\n### Data:\n")
                    markdown_lines.append(df.to_markdown(index=False))
                    markdown_lines.append("\n")
            
            # All sheets are included, no truncation message needed
            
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
            logger.error(f"Failed to parse spreadsheet: {str(e)}")
            raise
    
    async def _parse_csv(self, file_path: Path) -> Dict[str, Any]:
        """Parse CSV file"""
        import pandas as pd
        
        # Try different encodings
        encodings = ['utf-8', 'latin-1', 'cp1252', 'gbk']
        df = None
        
        for encoding in encodings:
            try:
                df = pd.read_csv(
                    file_path, 
                    encoding=encoding,
                    nrows=None,  # Read all rows
                    low_memory=False
                )
                logger.info(f"Successfully read CSV with {encoding} encoding")
                break
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.debug(f"Failed to read CSV with {encoding}: {e}")
        
        if df is None:
            # Last resort: read with errors='replace'
            df = pd.read_csv(
                file_path,
                encoding='utf-8',
                errors='replace',
                nrows=None,  # Read all rows
                low_memory=False
            )
        
        # Limit columns
        # No column limiting - use all columns
        
        return {"Sheet1": df}
    
    async def _parse_excel(self, file_path: Path) -> Dict[str, Any]:
        """Parse Excel file (XLS or XLSX)"""
        import pandas as pd
        
        sheets = {}
        
        # Read all sheets
        try:
            # Specify engine based on file extension
            if file_path.suffix.lower() == '.xls':
                excel_file = pd.ExcelFile(file_path, engine='xlrd')
            else:
                excel_file = pd.ExcelFile(file_path, engine='openpyxl')
            
            for sheet_name in excel_file.sheet_names:
                try:
                    df = pd.read_excel(
                        excel_file,
                        sheet_name=sheet_name,
                        nrows=None  # Read all rows
                    )
                    
                    # Limit columns
                    # No column limiting - use all columns
                    
                    sheets[sheet_name] = df
                    
                except Exception as e:
                    logger.warning(f"Failed to read sheet '{sheet_name}': {e}")
                    
        except Exception as e:
            logger.error(f"Failed to read Excel file: {e}")
            raise
        
        return sheets
    
    def _create_page_from_dataframe(
        self, 
        df: Any, 
        page_num: int,
        sheet_name: str = "Sheet"
    ) -> PageContent:
        """Create PageContent from pandas DataFrame"""
        page = PageContent(page_number=page_num)
        
        # Create text representation
        text_parts = [f"Sheet: {sheet_name}"]
        text_parts.append(f"Dimensions: {len(df)} rows × {len(df.columns)} columns")
        
        # Add column names
        text_parts.append(f"Columns: {', '.join(map(str, df.columns))}")
        
        # Add data summary
        if not df.empty:
            # Convert first few rows to string
            sample_text = df.to_string(index=False)
            text_parts.append("\nData Sample:")
            text_parts.append(sample_text)
            
            # Add statistics for numeric columns
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                text_parts.append("\nNumeric Column Statistics:")
                for col in numeric_cols:  # All numeric columns
                    stats = df[col].describe()
                    text_parts.append(f"{col}: mean={stats['mean']:.2f}, std={stats['std']:.2f}, min={stats['min']:.2f}, max={stats['max']:.2f}")
        
        page.raw_text = '\n'.join(text_parts)
        page.headings = [sheet_name]
        page.paragraphs = text_parts[1:]  # Everything except the title
        
        # Calculate counts
        page.calculate_counts()
        
        # Generate page-level markdown
        markdown_lines = []
        markdown_lines.append(f"## Sheet: {sheet_name}\n")
        markdown_lines.append(f"**Dimensions:** {len(df)} rows × {len(df.columns)} columns\n")
        
        # Add full data as table
        if not df.empty:
            markdown_lines.append("\n### Data:\n")
            markdown_lines.append(df.to_markdown(index=False))
            markdown_lines.append("\n")
        
        # Add tables if available (should have the main data table)
        if page.tables:
            for table in page.tables:
                if table.caption and table.caption != sheet_name:
                    markdown_lines.append(f"\n**{table.caption}:**\n")
                if table.headers:
                    markdown_lines.append("| " + " | ".join(str(h) for h in table.headers) + " |")
                    markdown_lines.append("|" + " --- |" * len(table.headers))
                for row in table.rows:
                    markdown_lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
                markdown_lines.append("\n")
        
        page.markdown_content = '\n'.join(markdown_lines)
        
        return page
    
    def _dataframe_to_table(self, df: Any, caption: str = "") -> Optional[ParsedTable]:
        """Convert pandas DataFrame to ParsedTable"""
        if df.empty:
            return None
        
        try:
            # Limit size for table
            display_df = df  # All rows and columns
            
            # Convert to table format
            headers = [str(col) for col in display_df.columns]
            rows = []
            
            for _, row in display_df.iterrows():
                row_data = [str(val) if pd.notna(val) else "" for val in row]
                rows.append(row_data)
            
            return ParsedTable(
                headers=headers,
                rows=rows,
                caption=caption or "Data Table"
            )
            
        except Exception as e:
            logger.debug(f"Failed to convert DataFrame to table: {e}")
            return None
    
    def _get_file_type(self, file_path: Path) -> FileType:
        """Determine file type from extension"""
        ext = file_path.suffix.lower()
        
        if ext == '.csv':
            return FileType.CSV
        elif ext == '.xlsx':
            return FileType.XLSX
        elif ext == '.xls':
            return FileType.XLS
        else:
            return FileType.UNKNOWN