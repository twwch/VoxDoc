#!/usr/bin/env python3
"""Debug URL parser detection"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.factory import ParserFactory
from app.models.request import ParserType
from app.config import get_settings

def test_url_debug():
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    url = "https://example.com/about"
    
    print(f"Testing URL: {url}")
    print("-" * 40)
    
    # Get all supported extensions
    all_extensions = ParserFactory.get_all_supported_extensions(parser_config)
    print(f"All supported extensions: {all_extensions}")
    
    # Check if .html and .htm are in the list
    web_extensions = {'.html', '.htm'}
    file_extensions = [ext for ext in all_extensions if ext not in web_extensions]
    print(f"File extensions (excluding web): {file_extensions}")
    
    # Check if URL ends with any file extension
    from urllib.parse import urlparse
    parsed = urlparse(url)
    path = parsed.path.lower()
    print(f"URL path: {path}")
    
    for ext in file_extensions:
        if path.endswith(ext):
            print(f"  - Matches extension: {ext}")
    
    # Try to get Crawl4AI directly
    print("\nTrying to get Crawl4AI parser...")
    try:
        parser = ParserFactory.get_parser(ParserType.CRAWL4AI, parser_config)
        if parser and parser.is_available():
            print("✅ Crawl4AI parser is available")
        else:
            print("❌ Crawl4AI parser is not available")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_url_debug()
