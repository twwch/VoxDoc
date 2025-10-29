#!/usr/bin/env python3
"""Test script for TextIn parser"""

import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.textin import TextInParser
from app.models.request import ParseMethod


async def test_textin_parser():
    """Test TextIn parser"""
    
    # Check if API credentials are set
    app_id = os.getenv('TEXTIN_APP_ID')
    secret_code = os.getenv('TEXTIN_SECRET_CODE')
    
    if not app_id or not secret_code:
        print("❌ TextIn API credentials not configured!")
        print("Please set TEXTIN_APP_ID and TEXTIN_SECRET_CODE in .env file")
        return False
    
    print("✅ TextIn API credentials found")
    
    # Create parser
    config = {
        'app_id': app_id,
        'secret_code': secret_code
    }
    
    parser = TextInParser(config)
    
    # Check if parser is available
    if not parser.is_available():
        print("❌ TextIn parser is not available")
        return False
    
    print("✅ TextIn parser is available")
    
    # Test with a sample PDF if provided
    if len(sys.argv) > 1:
        test_file = Path(sys.argv[1])
        if not test_file.exists():
            print(f"❌ Test file not found: {test_file}")
            return False
        
        print(f"📄 Testing with file: {test_file}")
        
        try:
            # Parse the file
            result = await parser.parse(test_file, ParseMethod.AUTO)
            
            print("\n📊 Parse Results:")
            print(f"  - Title: {result.document_metadata.title}")
            print(f"  - Pages: {result.document_metadata.page_count}")
            print(f"  - File type: {result.document_metadata.file_type}")
            print(f"  - Parser: {result.document_metadata.parser_used}")
            print(f"  - Parsing duration: {result.document_metadata.parsing_duration:.2f}s")
            
            if result.markdown_content:
                print(f"\n📝 Markdown content preview (first 500 chars):")
                print(result.markdown_content[:500])
            
            if result.pages:
                print(f"\n📖 Found {len(result.pages)} pages")
                for i, page in enumerate(result.pages[:3], 1):
                    print(f"  Page {i}: {len(page.content)} content items")
            
            print("\n✅ TextIn parser test successful!")
            return True
            
        except Exception as e:
            print(f"❌ Parse failed: {e}")
            return False
    else:
        print("\n💡 Tip: Provide a PDF file path to test parsing")
        print(f"   Usage: python {sys.argv[0]} <pdf_file>")
    
    return True


def main():
    """Main function"""
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Run test
    success = asyncio.run(test_textin_parser())
    
    if success:
        print("\n🎉 All tests passed!")
    else:
        print("\n⚠️  Some tests failed")
        sys.exit(1)


if __name__ == "__main__":
    main()