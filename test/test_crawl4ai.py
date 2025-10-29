#!/usr/bin/env python3
"""Test Crawl4AI availability"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.factory import ParserFactory
from app.models.request import ParserType
from app.config import get_settings

def test_crawl4ai():
    settings = get_settings()
    config = settings.to_service_config()
    parser_config = config.get("parser_config", {})
    
    # Check if Crawl4AI is available
    try:
        from crawl4ai import AsyncWebCrawler
        print("✅ Crawl4AI is installed")
    except ImportError:
        print("❌ Crawl4AI is not installed")
        print("Install with: pip install crawl4ai")
        return
    
    # Try to get Crawl4AI parser
    try:
        parser = ParserFactory.get_parser(ParserType.CRAWL4AI, parser_config)
        if parser.is_available():
            print("✅ Crawl4AI parser is available")
        else:
            print("❌ Crawl4AI parser is not available")
    except Exception as e:
        print(f"❌ Error getting Crawl4AI parser: {e}")

if __name__ == "__main__":
    test_crawl4ai()
