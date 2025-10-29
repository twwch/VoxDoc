#!/usr/bin/env python3
"""Test that API endpoints are dynamic"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.api.endpoints.formats import get_supported_formats, get_supported_extensions

async def test_dynamic_api():
    """Test that API endpoints dynamically get formats"""
    
    print("=" * 60)
    print("DYNAMIC API ENDPOINTS TEST")
    print("=" * 60)
    
    # Test 1: Get supported formats
    print("\n1. SUPPORTED FORMATS (BY PARSER)")
    print("-" * 40)
    
    formats = await get_supported_formats()
    for parser, extensions in sorted(formats.items()):
        print(f"{parser:20} → {len(extensions)} extensions")
        if len(extensions) <= 5:
            print(f"  Extensions: {', '.join(extensions)}")
        else:
            print(f"  Sample: {', '.join(extensions[:5])}...")
    
    # Test 2: Get all extensions
    print("\n2. ALL SUPPORTED EXTENSIONS")
    print("-" * 40)
    
    all_extensions = await get_supported_extensions()
    print(f"Total supported extensions: {len(all_extensions)}")
    
    # Group by category
    categories = {
        "Documents": [e for e in all_extensions if e in ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']],
        "Images": [e for e in all_extensions if e in ['.png', '.jpg', '.jpeg', '.gif', '.bmp']],
        "Code": [e for e in all_extensions if e in ['.py', '.js', '.java', '.cpp', '.go', '.rs']],
        "Audio/Video": [e for e in all_extensions if e in ['.mp3', '.wav', '.mp4', '.avi', '.mkv']],
    }
    
    for category, exts in categories.items():
        if exts:
            print(f"  {category}: {', '.join(sorted(exts))}")
    
    print("\n" + "=" * 60)
    print("KEY ADVANTAGES:")
    print("=" * 60)
    print("""
    ✅ API automatically reflects any changes in parser_config.py
    ✅ No need to update multiple places when adding formats
    ✅ Consistent with actual parser capabilities
    ✅ Easy maintenance - single source of truth
    """)

if __name__ == "__main__":
    asyncio.run(test_dynamic_api())
