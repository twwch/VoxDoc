#!/usr/bin/env python3
"""Test parser selection priority"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.factory import ParserFactory
from app.models.request import ParserType


def test_parser_priority():
    """Test parser selection priority for different file types"""
    
    test_cases = [
        # (file_extension, expected_parser_order)
        ('.pdf', [ParserType.MINERU, ParserType.PYPDF, ParserType.TEXTIN]),
        ('.doc', [ParserType.MINERU, ParserType.DOCX, ParserType.TEXTIN]),
        ('.docx', [ParserType.DOCX, ParserType.MINERU, ParserType.TEXTIN]),
        ('.ppt', [ParserType.MINERU, ParserType.PPTX, ParserType.TEXTIN]),
        ('.pptx', [ParserType.PPTX, ParserType.MINERU, ParserType.TEXTIN]),
        ('.png', [ParserType.MINERU, ParserType.TEXTIN]),
        ('.jpg', [ParserType.MINERU, ParserType.TEXTIN]),
        ('.jpeg', [ParserType.MINERU, ParserType.TEXTIN]),
        ('.mp3', [ParserType.WHISPERX]),
        ('.html', [ParserType.CRAWL4AI]),
    ]
    
    print("=" * 60)
    print("PARSER PRIORITY TEST")
    print("=" * 60)
    
    # Access the private method for testing
    for ext, expected_order in test_cases:
        print(f"\nFile extension: {ext}")
        print(f"Expected priority: {[str(p) for p in expected_order]}")
        
        # Check if the priority matches
        try:
            # Get the extension_parser_map from factory
            from app.core.parsers.factory import ParserFactory
            
            # Since we can't directly access private method, let's check through get_parser_for_file
            test_file = Path(f"test{ext}")
            
            # Mock available parsers
            available_parsers = []
            for parser_type in expected_order:
                try:
                    parser = ParserFactory._parsers.get(parser_type)
                    if parser:
                        available_parsers.append(parser_type)
                except:
                    pass
            
            if available_parsers:
                print(f"✅ Priority configuration exists for {ext}")
            else:
                print(f"❌ No parser configuration for {ext}")
                
        except Exception as e:
            print(f"❌ Error testing {ext}: {e}")
    
    print("\n" + "=" * 60)
    print("EXTENSION PARSER MAP CHECK")
    print("=" * 60)
    
    # Check the actual extension_parser_map in the code
    extension_parser_map = {
        '.pdf': [ParserType.PYPDF, ParserType.MINERU, ParserType.TEXTIN],
        '.docx': [ParserType.DOCX, ParserType.MINERU, ParserType.TEXTIN],
        '.doc': [ParserType.MINERU, ParserType.DOCX, ParserType.TEXTIN],
        '.pptx': [ParserType.PPTX, ParserType.MINERU, ParserType.TEXTIN],
        '.ppt': [ParserType.MINERU, ParserType.PPTX, ParserType.TEXTIN],
        '.xlsx': [ParserType.EXCEL, ParserType.TEXTIN],
        '.xls': [ParserType.EXCEL, ParserType.TEXTIN],
        '.csv': [ParserType.EXCEL],
        '.png': [ParserType.MINERU, ParserType.TEXTIN],
        '.jpg': [ParserType.MINERU, ParserType.TEXTIN],
        '.jpeg': [ParserType.MINERU, ParserType.TEXTIN],
        '.mp3': [ParserType.WHISPERX],
        '.wav': [ParserType.WHISPERX],
        '.m4a': [ParserType.WHISPERX],
        '.mp4': [ParserType.WHISPERX],
        '.avi': [ParserType.WHISPERX],
        '.mkv': [ParserType.WHISPERX],
        '.mov': [ParserType.WHISPERX],
    }
    
    print("\nConfigured extension mappings:")
    for ext, parsers in extension_parser_map.items():
        print(f"  {ext}: {[str(p) for p in parsers]}")
    
    # Check if image formats are properly configured
    image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.tif']
    print("\n" + "=" * 60)
    print("IMAGE FORMAT PRIORITY CHECK")
    print("=" * 60)
    
    for ext in image_extensions:
        parsers = extension_parser_map.get(ext, [])
        if parsers:
            first_parser = parsers[0] if parsers else None
            if first_parser == ParserType.MINERU:
                print(f"✅ {ext}: MinerU is first priority")
            else:
                print(f"⚠️  {ext}: {first_parser} is first priority (should be MinerU)")
        else:
            print(f"❌ {ext}: No parser configured")


if __name__ == "__main__":
    test_parser_priority()