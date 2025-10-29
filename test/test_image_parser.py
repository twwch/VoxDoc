#!/usr/bin/env python3
"""Test image file parser selection"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.factory import ParserFactory
from app.config import get_settings


def test_image_parser_selection():
    """Test that image files are handled by correct parsers"""
    
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    # Test image files
    image_files = [
        Path("test.png"),
        Path("test.jpg"),
        Path("test.jpeg"),
        Path("test.gif"),
        Path("test.bmp")
    ]
    
    print("=" * 60)
    print("IMAGE FILE PARSER SELECTION TEST")
    print("=" * 60)
    
    for image_file in image_files:
        print(f"\nTesting: {image_file}")
        print("-" * 40)
        
        try:
            # Get parser for image file
            parser = ParserFactory.get_parser_for_file(
                file_path=image_file,
                config=parser_config
            )
            
            parser_name = parser.__class__.__name__
            print(f"✅ Selected parser: {parser_name}")
            
            # Verify it's not Crawl4AI
            if "Crawl4AI" in parser_name:
                print("❌ ERROR: Crawl4AI should not handle image files!")
            elif "MinerU" in parser_name:
                print("✅ CORRECT: MinerU can handle image files with OCR")
            elif "TextIn" in parser_name:
                print("✅ CORRECT: TextIn can handle image files with OCR")
            else:
                print(f"⚠️  WARNING: Unexpected parser {parser_name} for image file")
                
        except Exception as e:
            print(f"❌ Error: {e}")
    
    # Test supported formats
    print("\n" + "=" * 60)
    print("SUPPORTED FORMATS BY PARSER")
    print("=" * 60)
    
    supported_formats = ParserFactory.get_supported_formats(parser_config)
    
    for parser_name, extensions in supported_formats.items():
        print(f"\n{parser_name}:")
        print(f"  Extensions: {', '.join(extensions)}")
        
        # Check if Crawl4AI has image extensions
        if "CRAWL4AI" in parser_name.upper():
            image_exts = ['.png', '.jpg', '.jpeg', '.gif', '.bmp']
            unwanted = [ext for ext in image_exts if ext in extensions]
            if unwanted:
                print(f"  ❌ ERROR: Crawl4AI should not support image formats: {unwanted}")
            else:
                print(f"  ✅ CORRECT: Crawl4AI does not support image formats")


if __name__ == "__main__":
    test_image_parser_selection()