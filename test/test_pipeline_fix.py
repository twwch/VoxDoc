#!/usr/bin/env python3
"""Test pipeline endpoint with image URLs"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.api.endpoints.pipeline import _is_web_page_url
from app.core.parsers.factory import ParserFactory
from app.config import get_settings

def test_pipeline_url_detection():
    """Test that URLs are correctly classified"""
    
    print("=" * 60)
    print("PIPELINE URL DETECTION TEST")
    print("=" * 60)
    
    # Test cases
    test_urls = [
        ("/document.pdf", False, "PDF file"),
        ("/image.png", False, "PNG image"),
        ("/photo.jpg", False, "JPG image"),
        ("/picture.jpeg", False, "JPEG image"),
        ("/graphic.gif", False, "GIF image"),
        ("/bitmap.bmp", False, "BMP image"),
        ("/doc.docx", False, "Word document"),
        ("/sheet.xlsx", False, "Excel spreadsheet"),
        ("/audio.mp3", False, "MP3 audio"),
        ("/video.mp4", False, "MP4 video"),
        ("/archive.zip", False, "ZIP archive"),
        ("/page.html", True, "HTML page"),
        ("/index.htm", True, "HTM page"),
        ("/", True, "Root path"),
        ("/about", True, "About page"),
        ("/contact-us", True, "Contact page"),
    ]
    
    print("\nURL path classification:")
    print("-" * 40)
    
    for path, expected_is_web, description in test_urls:
        is_web = _is_web_page_url(path)
        
        if is_web == expected_is_web:
            status = "✅"
        else:
            status = "❌"
        
        result = "Web page" if is_web else "File download"
        print(f"{status} {path:20} → {result:15} ({description})")
    
    # Show supported extensions
    print("\n" + "=" * 60)
    print("SUPPORTED FILE EXTENSIONS (DYNAMIC)")
    print("=" * 60)
    
    settings = get_settings()
    config = settings.to_service_config()
    all_extensions = ParserFactory.get_all_supported_extensions(config.get("parser_config"))
    
    # Group by category
    categories = {
        "Documents": [e for e in all_extensions if e in ['.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.csv']],
        "Images": [e for e in all_extensions if e in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.tif', '.webp']],
        "Audio/Video": [e for e in all_extensions if e in ['.mp3', '.wav', '.m4a', '.mp4', '.avi', '.mkv', '.mov', '.flac', '.ogg', '.webm']],
        "Web": [e for e in all_extensions if e in ['.html', '.htm']],
    }
    
    for category, exts in categories.items():
        if exts:
            print(f"{category}: {', '.join(sorted(exts))}")

if __name__ == "__main__":
    test_pipeline_url_detection()
