#!/usr/bin/env python3
"""Test centralized parser configuration"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.parser_config import ParserConfig
from app.models.request import ParserType

def test_centralized_config():
    """Test that centralized configuration works correctly"""
    
    print("=" * 60)
    print("CENTRALIZED CONFIGURATION TEST")
    print("=" * 60)
    
    # Test 1: Get parsers for specific extensions
    print("\n1. EXTENSION TO PARSER MAPPING")
    print("-" * 40)
    
    test_extensions = [
        '.pdf', '.docx', '.png', '.mp3', '.py', '.html'
    ]
    
    for ext in test_extensions:
        parsers = ParserConfig.get_parsers_for_extension(ext)
        parser_names = [str(p) for p in parsers]
        print(f"{ext:6} → {' → '.join(parser_names)}")
    
    # Test 2: Get all supported extensions
    print("\n2. ALL SUPPORTED EXTENSIONS")
    print("-" * 40)
    all_extensions = ParserConfig.get_all_supported_extensions()
    print(f"Total extensions: {len(all_extensions)}")
    print(f"First 10: {all_extensions[:10]}")
    print(f"Last 10: {all_extensions[-10:]}")
    
    # Test 3: Get extensions for specific parser
    print("\n3. EXTENSIONS BY PARSER")
    print("-" * 40)
    
    test_parsers = [
        ParserType.PLAINTEXT,
        ParserType.MINERU,
        ParserType.WHISPERX,
        ParserType.CRAWL4AI
    ]
    
    for parser_type in test_parsers:
        extensions = ParserConfig.get_extensions_for_parser(parser_type)
        print(f"{str(parser_type):15} handles {len(extensions)} extensions")
        if extensions:
            print(f"  Sample: {extensions[:5]}...")
    
    # Test 4: Parser extension map
    print("\n4. COMPLETE PARSER MAP")
    print("-" * 40)
    
    parser_map = ParserConfig.get_parser_extension_map()
    for parser_type, extensions in parser_map.items():
        print(f"{str(parser_type):15} → {len(extensions)} extensions")
    
    # Test 5: Web extension check
    print("\n5. WEB EXTENSION CHECK")
    print("-" * 40)
    
    test_exts = ['.html', '.htm', '.pdf', '.jpg', '.css']
    for ext in test_exts:
        is_web = ParserConfig.is_web_extension(ext)
        print(f"{ext:6} is web extension: {is_web}")
    
    # Test 6: Default pipeline
    print("\n6. DEFAULT PIPELINE")
    print("-" * 40)
    default = ParserConfig.get_default_pipeline()
    print(f"Default pipeline: {' → '.join(str(p) for p in default)}")
    
    print("\n" + "=" * 60)
    print("BENEFITS OF CENTRALIZED CONFIG:")
    print("=" * 60)
    print("""
    ✅ Single source of truth for parser priorities
    ✅ No duplication between factory and pipeline service
    ✅ Easy to add new file types - just update one place
    ✅ Dynamic API endpoints - no hardcoded lists
    ✅ Consistent behavior across the entire system
    """)

if __name__ == "__main__":
    test_centralized_config()
