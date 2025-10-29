#!/usr/bin/env python3
"""Test that new formats are automatically recognized"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.factory import ParserFactory
from app.config import get_settings

def test_new_format_recognition():
    """Test that newly added formats are automatically recognized in URLs"""
    
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    print("=" * 60)
    print("NEW FORMAT AUTO-RECOGNITION TEST")
    print("=" * 60)
    
    # Test some of the newly supported formats
    test_cases = [
        ("https://example.com/audio.flac", "FLAC audio file"),
        ("https://example.com/audio.ogg", "OGG audio file"),
        ("https://example.com/video.webm", "WebM video file"),
        ("https://example.com/video.wmv", "WMV video file"),
        ("https://example.com/video.flv", "FLV video file"),
    ]
    
    print("\nTesting newly added formats in URLs:")
    print("-" * 40)
    
    for url, description in test_cases:
        parser = ParserFactory.get_parser_for_url(url, config=parser_config)
        
        if parser is None:
            print(f"✅ {url:35} → Detected as file ({description})")
        else:
            print(f"❌ {url:35} → Incorrectly routed to {parser.__class__.__name__}")
    
    print("\n" + "=" * 60)
    print("KEY BENEFIT OF DYNAMIC DETECTION:")
    print("=" * 60)
    print("""
    The get_parser_for_url method now dynamically detects all supported
    file extensions from registered parsers. This means:
    
    1. When WhisperX adds support for .flac, .ogg, .webm, etc., these
       formats are automatically recognized in URLs
       
    2. No need to manually update the hardcoded list in get_parser_for_url
    
    3. Any new parser with new formats will be automatically integrated
    
    4. Reduces maintenance burden and prevents bugs from outdated lists
    """)

if __name__ == "__main__":
    test_new_format_recognition()
