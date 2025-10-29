#!/usr/bin/env python3
"""Test URL parser detection for files"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.factory import ParserFactory
from app.config import get_settings

def test_url_file_detection():
    """Test that file URLs are properly detected"""
    
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    # Test URLs
    test_urls = [
        "https://example.com/document.pdf",
        "https://example.com/image.png",
        "https://example.com/photo.jpg",
        "https://example.com/file.jpeg",
        "https://example.com/doc.docx",
        "https://example.com/presentation.pptx",
        "https://example.com/audio.mp3",
        "https://example.com/video.mp4",
        "https://example.com/page.html",
        "https://example.com/",
        "https://example.com/about",
    ]
    
    print("=" * 60)
    print("URL FILE DETECTION TEST")
    print("=" * 60)
    
    for url in test_urls:
        print(f"\nTesting: {url}")
        print("-" * 40)
        
        parser = ParserFactory.get_parser_for_url(url, config=parser_config)
        
        if parser is None:
            print("✅ Detected as downloadable file (will use file parsers)")
        else:
            parser_name = parser.__class__.__name__
            print(f"🌐 Detected as web page (using {parser_name})")
            
            # Check if it's correct
            if any(url.endswith(ext) for ext in ['.pdf', '.png', '.jpg', '.jpeg', '.docx', '.pptx', '.mp3', '.mp4']):
                print("❌ ERROR: Should be detected as downloadable file!")
            elif url.endswith('.html') or not any(url.endswith(ext) for ext in ['.pdf', '.png', '.jpg', '.jpeg', '.docx', '.pptx', '.mp3', '.mp4', '.html']):
                if "Crawl4AI" in parser_name:
                    print("✅ CORRECT: Web page handled by Crawl4AI")
                else:
                    print(f"⚠️ WARNING: Web page handled by {parser_name}")

if __name__ == "__main__":
    test_url_file_detection()
