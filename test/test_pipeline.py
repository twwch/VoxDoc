#!/usr/bin/env python3
"""Test pipeline parser endpoint"""

import asyncio
import sys
from pathlib import Path
from typing import Dict, Any

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.models.request import ParseRequest, ParserType
from app.core.services.pipeline_service import PipelineParserService
from app.config import get_settings


async def test_pipeline_parsing():
    """Test pipeline parsing strategy"""
    
    # Get configuration
    settings = get_settings()
    config = settings.to_service_config()
    
    # Create pipeline service
    service = PipelineParserService(config)
    
    print("=" * 60)
    print("PIPELINE PARSER TEST")
    print("=" * 60)
    
    # Show pipeline configuration
    print("\n📋 Pipeline Configuration:")
    print("-" * 40)
    pipeline_order = service.get_pipeline_order()
    for file_type, parsers in pipeline_order.items():
        print(f"  {file_type:15} → {' → '.join(parsers)}")
    
    # Show parser status
    print("\n🔍 Parser Status:")
    print("-" * 40)
    parser_status = service.get_parser_status()
    for parser, available in parser_status.items():
        status = "✅" if available else "❌"
        parser_name = str(parser).split('.')[-1]
        print(f"  {status} {parser_name}")
    
    # Test with different scenarios if URL provided
    if len(sys.argv) > 1:
        test_url = sys.argv[1]
        print(f"\n🧪 Testing Pipeline with: {test_url}")
        print("-" * 40)
        
        request = ParseRequest(
            url=test_url,
            include_images=True,
            include_tables=True,
            timeout=60
        )
        
        try:
            # Test pipeline parsing
            result = await service.parse_with_pipeline(request)
            
            print("\n✅ Pipeline Parsing Successful!")
            print("\n📊 Results:")
            print(f"  Parser Used: {result.document_metadata.parser_used}")
            
            if result.document_metadata.custom_metadata:
                metadata = result.document_metadata.custom_metadata
                print(f"  Pipeline Used: {metadata.get('pipeline_used', False)}")
                print(f"  Parsers Tried: {', '.join(metadata.get('parsers_tried', []))}")
                if 'pipeline_position' in metadata:
                    print(f"  Success at Position: {metadata['pipeline_position']}")
            
            print(f"\n  File Type: {result.document_metadata.file_type}")
            print(f"  Total Pages: {result.document_metadata.total_pages}")
            
            if result.pages:
                print(f"  Pages Parsed: {len(result.pages)}")
            
            if result.markdown_content:
                preview_len = min(500, len(result.markdown_content))
                print(f"\n📝 Content Preview ({preview_len} chars):")
                print("-" * 40)
                print(result.markdown_content[:preview_len])
                if len(result.markdown_content) > 500:
                    print("...")
            
        except Exception as e:
            print(f"\n❌ Pipeline Parsing Failed:")
            print(f"  Error: {e}")
    
    else:
        print("\n💡 Usage: python test_pipeline.py <url>")
        print("\nExample URLs:")
        print("  - https://example.com/document.pdf")
        print("  - https://example.com/webpage.html")
        print("  - https://example.com/data.xlsx")


def test_pipeline_logic():
    """Test pipeline logic for different file types"""
    
    print("\n" + "=" * 60)
    print("PIPELINE LOGIC TEST")
    print("=" * 60)
    
    # Get configuration
    settings = get_settings()
    config = settings.to_service_config()
    service = PipelineParserService(config)
    
    # Test file types
    test_files = [
        ("document.pdf", ["PYPDF", "MINERU", "TEXTIN"]),
        ("report.docx", ["DOCX", "MINERU", "TEXTIN"]),
        ("data.xlsx", ["EXCEL", "MINERU", "TEXTIN"]),
        ("presentation.pptx", ["PPTX", "MINERU", "TEXTIN"]),
        ("audio.mp3", ["WHISPERX"]),
        ("video.mp4", ["WHISPERX"]),
        ("unknown.xyz", ["MINERU", "TEXTIN"]),
    ]
    
    print("\n🧪 Testing Pipeline Selection Logic:")
    print("-" * 40)
    
    all_correct = True
    for filename, expected in test_files:
        file_path = Path(filename)
        pipeline = service._get_pipeline_for_file(file_path)
        pipeline_names = [str(p).split('.')[-1] for p in pipeline]
        
        is_correct = pipeline_names == expected
        status = "✅" if is_correct else "❌"
        
        print(f"{status} {filename:20} → {' → '.join(pipeline_names)}")
        
        if not is_correct:
            print(f"   Expected: {' → '.join(expected)}")
            all_correct = False
    
    if all_correct:
        print("\n✅ All pipeline logic tests passed!")
    else:
        print("\n❌ Some pipeline logic tests failed!")
    
    return all_correct


async def main():
    """Main test function"""
    
    # Test pipeline logic
    logic_ok = test_pipeline_logic()
    
    # Test actual parsing
    await test_pipeline_parsing()
    
    if logic_ok:
        print("\n🎉 Pipeline tests completed successfully!")
    else:
        print("\n⚠️ Some tests failed, please review")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())