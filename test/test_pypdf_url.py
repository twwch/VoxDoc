#!/usr/bin/env python
"""Test PyPDF parser with URL"""

import asyncio
import json
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.models.request import ParseRequest, ParserType, ParseMethod
from app.core.services.parser_service import ParserService


async def test_pypdf_with_url():
    """Test PyPDF parser with a PDF URL"""
    
    # Create parse request
    request = ParseRequest(
        url="https://cdn-aws.iweaver.ai/docx/2025/08/31/6104f80d-6452-45be-a403-81afc577c3e1/1999yl.pdf",
        parser_type=ParserType.PYPDF,
        parse_method=ParseMethod.AUTO,
        include_images=True,
        include_metadata=True,
        include_tables=True,
        timeout=300
    )
    
    print("Testing PyPDF parser with PDF URL...")
    print(f"URL: {request.url}")
    print(f"Parser: {request.parser_type}")
    print("-" * 60)
    
    # Create parser service
    service = ParserService({
        "temp_dir": "/tmp/parser",
        "cleanup_delay": 10
    })
    
    try:
        # Parse the document
        document = await service.parse_from_url(request)
        
        print("✅ Parsing successful!")
        print(f"Parser used: {document.document_metadata.parser_used}")
        print(f"File type: {document.document_metadata.file_type}")
        print(f"Total pages: {document.document_metadata.total_pages}")
        
        if document.document_metadata.title:
            print(f"Title: {document.document_metadata.title}")
        
        if document.pages and document.pages[0].raw_text:
            preview = document.pages[0].raw_text[:200]
            print(f"\nFirst page preview:\n{preview}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_pypdf_with_url())
    sys.exit(0 if success else 1)