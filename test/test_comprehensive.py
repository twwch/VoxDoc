#!/usr/bin/env python3
"""Comprehensive test of parser selection"""

import sys
from pathlib import Path

# Add parent directory to path  
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.factory import ParserFactory
from app.config import get_settings

def test_comprehensive():
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    print("=" * 60)
    print("COMPREHENSIVE PARSER SELECTION TEST")
    print("=" * 60)
    
    # Test file-based parser selection
    print("\n1. FILE-BASED PARSER SELECTION")
    print("-" * 40)
    
    test_files = [
        ("document.pdf", "MinerU or PyPDF"),
        ("image.png", "MinerU (OCR)"),
        ("photo.jpg", "MinerU (OCR)"),
        ("document.docx", "DOCX or MinerU"),
        ("spreadsheet.xlsx", "Excel"),
        ("audio.mp3", "WhisperX"),
        ("video.mp4", "WhisperX"),
    ]
    
    for filename, expected in test_files:
        file_path = Path(filename)
        try:
            parser = ParserFactory.get_parser_for_file(file_path, config=parser_config)
            parser_name = parser.__class__.__name__.replace("Parser", "")
            print(f"✅ {filename:20} → {parser_name:15} (expected: {expected})")
        except Exception as e:
            print(f"❌ {filename:20} → Error: {e}")
    
    # Test URL-based parser selection
    print("\n2. URL-BASED PARSER SELECTION")
    print("-" * 40)
    
    test_urls = [
        ("https://example.com/doc.pdf", None, "File download"),
        ("https://example.com/img.png", None, "File download"),
        ("https://example.com/", "Crawl4AI", "Web page"),
        ("https://example.com/about", "Crawl4AI", "Web page"),
        ("https://example.com/page.html", "Crawl4AI", "Web page"),
    ]
    
    for url, expected_parser, description in test_urls:
        parser = ParserFactory.get_parser_for_url(url, config=parser_config)
        if parser is None:
            result = "None (download)"
        else:
            result = parser.__class__.__name__.replace("Parser", "")
        
        if expected_parser is None:
            if parser is None:
                print(f"✅ {url:35} → {result:15} ({description})")
            else:
                print(f"❌ {url:35} → {result:15} (should be download)")
        else:
            if result == expected_parser:
                print(f"✅ {url:35} → {result:15} ({description})")
            else:
                print(f"❌ {url:35} → {result:15} (expected {expected_parser})")
    
    # Test dynamic extension support
    print("\n3. DYNAMIC EXTENSION SUPPORT")
    print("-" * 40)
    
    all_extensions = ParserFactory.get_all_supported_extensions(parser_config)
    print(f"Total supported extensions: {len(all_extensions)}")
    
    # Group by category
    categories = {
        "Documents": ['.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.csv'],
        "Images": ['.png', '.jpg', '.jpeg', '.gif', '.bmp'],
        "Audio": ['.mp3', '.wav', '.m4a', '.flac', '.ogg'],
        "Video": ['.mp4', '.avi', '.mkv', '.mov', '.wmv'],
        "Web": ['.html', '.htm']
    }
    
    for category, exts in categories.items():
        supported = [ext for ext in exts if ext in all_extensions]
        print(f"  {category:10} {len(supported)}/{len(exts)}: {', '.join(supported)}")
    
    print("\n✅ All tests completed!")

if __name__ == "__main__":
    test_comprehensive()
