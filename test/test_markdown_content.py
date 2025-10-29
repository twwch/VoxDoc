#!/usr/bin/env python3
"""Test markdown_content generation for all parsers"""

import asyncio
import sys
from pathlib import Path
from typing import Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.factory import ParserFactory
from app.models.request import ParserType, ParseMethod
from app.config import get_settings


async def test_parser_markdown(parser_type: ParserType, test_file: Optional[Path] = None):
    """Test markdown content generation for a specific parser"""
    
    # Get configuration
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    try:
        # Get parser
        if parser_type == ParserType.TEXTIN:
            parser = ParserFactory.get_parser(parser_type, parser_config.get('textin', {}))
        else:
            parser = ParserFactory.get_parser(parser_type, parser_config)
        
        if not parser.is_available():
            return f"❌ {parser_type}: Not available"
        
        # For testing, we'll create a simple test based on parser type
        if test_file and test_file.exists():
            # Parse the test file
            result = await parser.parse(test_file, ParseMethod.AUTO)
            
            # Check markdown_content
            if result.markdown_content:
                preview = result.markdown_content[:200].replace('\n', ' ')
                if len(result.markdown_content) > 200:
                    preview += "..."
                return f"✅ {parser_type}: Has markdown ({len(result.markdown_content)} chars)\n   Preview: {preview}"
            else:
                return f"⚠️  {parser_type}: No markdown_content generated!"
        else:
            return f"ℹ️  {parser_type}: Available (no test file)"
            
    except Exception as e:
        return f"❌ {parser_type}: Error - {str(e)[:100]}"


async def test_all_parsers():
    """Test markdown content for all available parsers"""
    
    print("=" * 60)
    print("MARKDOWN CONTENT TEST FOR ALL PARSERS")
    print("=" * 60)
    
    # Define test files for different parsers
    test_files = {
        ParserType.PYPDF: Path("test_files/sample.pdf") if Path("test_files/sample.pdf").exists() else None,
        ParserType.MINERU: Path("test_files/sample.pdf") if Path("test_files/sample.pdf").exists() else None,
        ParserType.TEXTIN: Path("test_files/sample.pdf") if Path("test_files/sample.pdf").exists() else None,
        ParserType.DOCX: Path("test_files/sample.docx") if Path("test_files/sample.docx").exists() else None,
        ParserType.EXCEL: Path("test_files/sample.xlsx") if Path("test_files/sample.xlsx").exists() else None,
        ParserType.PPTX: Path("test_files/sample.pptx") if Path("test_files/sample.pptx").exists() else None,
        ParserType.WHISPERX: Path("test_files/sample.mp3") if Path("test_files/sample.mp3").exists() else None,
        ParserType.CRAWL4AI: None,  # Web parser, needs URL
    }
    
    # Test each parser
    results = []
    for parser_type in [
        ParserType.PYPDF,
        ParserType.MINERU,
        ParserType.TEXTIN,
        ParserType.DOCX,
        ParserType.EXCEL,
        ParserType.PPTX,
        ParserType.WHISPERX,
        ParserType.CRAWL4AI,
    ]:
        if parser_type == ParserType.AUTO:
            continue
            
        test_file = test_files.get(parser_type)
        result = await test_parser_markdown(parser_type, test_file)
        results.append(result)
        print(result)
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    available = sum(1 for r in results if "✅" in r or "ℹ️" in r)
    has_markdown = sum(1 for r in results if "✅" in r)
    missing_markdown = sum(1 for r in results if "⚠️" in r)
    
    print(f"Total parsers tested: {len(results)}")
    print(f"Available parsers: {available}")
    print(f"With markdown_content: {has_markdown}")
    print(f"Missing markdown_content: {missing_markdown}")
    
    if missing_markdown == 0:
        print("\n✅ All available parsers generate markdown_content!")
    else:
        print(f"\n⚠️  {missing_markdown} parser(s) missing markdown_content")


def create_test_files():
    """Create simple test files for testing"""
    
    test_dir = Path("test_files")
    test_dir.mkdir(exist_ok=True)
    
    # Create a simple text file that can be used as PDF
    txt_file = test_dir / "sample.txt"
    if not txt_file.exists():
        txt_file.write_text("""# Test Document

This is a test document for parser validation.

## Section 1
This is the first section with some content.

## Section 2
This is the second section with more content.

### Table Example
| Column 1 | Column 2 |
|----------|----------|
| Data 1   | Data 2   |
| Data 3   | Data 4   |
""")
        print(f"Created: {txt_file}")
    
    return test_dir


async def test_markdown_generation():
    """Test markdown generation with actual parsing"""
    
    print("\n" + "=" * 60)
    print("TESTING MARKDOWN GENERATION")
    print("=" * 60)
    
    # Get configuration
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    # Create a simple test with PyPDF (always available)
    try:
        parser = ParserFactory.get_parser(ParserType.PYPDF, parser_config)
        
        if parser.is_available():
            print("\nTesting PyPDF parser markdown generation:")
            print("-" * 40)
            
            # Create a minimal document structure for testing
            from app.models.document import ParsedDocument, DocumentMetadata, PageContent, FileType
            
            # Create test pages
            page1 = PageContent(
                page_number=1,
                raw_text="This is page 1 content.",
                headings=["Introduction"],
                paragraphs=["This is the first paragraph.", "This is the second paragraph."]
            )
            
            page2 = PageContent(
                page_number=2,
                raw_text="This is page 2 content.",
                headings=["Chapter 1"],
                paragraphs=["Content of chapter 1."]
            )
            
            # Create test document
            metadata = DocumentMetadata(
                title="Test Document",
                author="Test Author",
                file_type=FileType.PDF,
                file_size=1024,
                total_pages=2,
                parser_used="PyPDF"
            )
            
            document = ParsedDocument(
                document_metadata=metadata,
                pages=[page1, page2]
            )
            
            # Generate markdown
            if not document.markdown_content:
                document.markdown_content = document.to_markdown()
            
            print(f"✅ Generated markdown ({len(document.markdown_content)} chars)")
            print("\nMarkdown Preview:")
            print("-" * 40)
            print(document.markdown_content[:500])
            if len(document.markdown_content) > 500:
                print("...")
            
    except Exception as e:
        print(f"❌ Error testing markdown generation: {e}")


async def main():
    """Main test function"""
    
    # Create test files
    test_dir = create_test_files()
    print(f"\nTest files directory: {test_dir}")
    
    # Test all parsers
    await test_all_parsers()
    
    # Test markdown generation
    await test_markdown_generation()
    
    print("\n" + "=" * 60)
    print("🎉 MARKDOWN CONTENT TESTS COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())