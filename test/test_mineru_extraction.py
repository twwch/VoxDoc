#!/usr/bin/env python3
"""Test MinerU table and image extraction"""

import asyncio
import sys
import json
from pathlib import Path
from typing import Dict, Any

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.mineru import MinerUParser
from app.models.document import ParsedTable, ParsedImage


def create_test_data() -> Dict[str, Any]:
    """Create sample MinerU-like output data for testing"""
    return {
        "pages": [
            {
                "page_no": 1,
                "items": [
                    {
                        "type": "text",
                        "text": "This is a test document"
                    },
                    {
                        "type": "table",
                        "text": "| Column 1 | Column 2 | Column 3 |\n|----------|----------|----------|\n| Data 1   | Data 2   | Data 3   |\n| Data 4   | Data 5   | Data 6   |",
                        "table_data": {
                            "title": "Test Table 1",
                            "headers": ["Column 1", "Column 2", "Column 3"],
                            "rows": [
                                ["Data 1", "Data 2", "Data 3"],
                                ["Data 4", "Data 5", "Data 6"]
                            ]
                        }
                    },
                    {
                        "type": "image",
                        "image_path": "/path/to/image.png",
                        "caption": "Test Image 1",
                        "alt_text": "A test image"
                    },
                    {
                        "type": "table",
                        "cells": [
                            {"row": 0, "col": 0, "text": "Header A"},
                            {"row": 0, "col": 1, "text": "Header B"},
                            {"row": 1, "col": 0, "text": "Value 1"},
                            {"row": 1, "col": 1, "text": "Value 2"},
                            {"row": 2, "col": 0, "text": "Value 3"},
                            {"row": 2, "col": 1, "text": "Value 4"}
                        ]
                    },
                    {
                        "type": "table",
                        "rows": [
                            ["Name", "Age", "City"],
                            ["Alice", "30", "New York"],
                            ["Bob", "25", "Los Angeles"]
                        ]
                    },
                    {
                        "type": "image",
                        "url": "https://example.com/image.jpg",
                        "name": "Remote Image",
                        "caption": "An image from URL"
                    }
                ]
            }
        ]
    }


def test_table_extraction():
    """Test various table extraction methods"""
    parser = MinerUParser()
    
    print("=" * 60)
    print("TESTING TABLE EXTRACTION")
    print("=" * 60)
    
    # Test 1: Table with table_data
    print("\n1. Testing table with table_data:")
    table_item1 = {
        "table_data": {
            "title": "Sales Report",
            "headers": ["Product", "Q1", "Q2", "Q3"],
            "rows": [
                ["Widget A", "100", "150", "200"],
                ["Widget B", "80", "120", "160"]
            ]
        }
    }
    table1 = parser._extract_table_from_item(table_item1)
    if table1:
        print(f"   ✅ Extracted table: {table1.title}")
        print(f"      Headers: {table1.headers}")
        print(f"      Rows: {len(table1.rows)} rows")
    else:
        print("   ❌ Failed to extract table")
    
    # Test 2: Table with cells
    print("\n2. Testing table with cells:")
    table_item2 = {
        "cells": [
            {"row": 0, "col": 0, "text": "Name"},
            {"row": 0, "col": 1, "text": "Score"},
            {"row": 1, "col": 0, "text": "John"},
            {"row": 1, "col": 1, "text": "95"},
            {"row": 2, "col": 0, "text": "Jane"},
            {"row": 2, "col": 1, "text": "98"}
        ]
    }
    table2 = parser._extract_table_from_item(table_item2)
    if table2:
        print(f"   ✅ Extracted table from cells")
        print(f"      Headers: {table2.headers}")
        print(f"      Rows: {len(table2.rows)} rows")
    else:
        print("   ❌ Failed to extract table")
    
    # Test 3: Table with markdown text
    print("\n3. Testing table with markdown text:")
    table_item3 = {
        "text": "| Country | Capital | Population |\n|---------|---------|------------|\n| USA | Washington | 330M |\n| China | Beijing | 1.4B |"
    }
    table3 = parser._extract_table_from_item(table_item3)
    if table3:
        print(f"   ✅ Extracted table from markdown")
        print(f"      Headers: {table3.headers}")
        print(f"      Rows: {len(table3.rows)} rows")
    else:
        print("   ❌ Failed to extract table")
    
    # Test 4: Table with rows array
    print("\n4. Testing table with rows array:")
    table_item4 = {
        "rows": [
            ["Item", "Price", "Quantity"],
            ["Apple", "$1.00", "10"],
            ["Orange", "$0.80", "15"]
        ],
        "title": "Inventory"
    }
    table4 = parser._extract_table_from_item(table_item4)
    if table4:
        print(f"   ✅ Extracted table: {table4.title}")
        print(f"      Headers: {table4.headers}")
        print(f"      Rows: {len(table4.rows)} rows")
    else:
        print("   ❌ Failed to extract table")


def test_image_extraction():
    """Test various image extraction methods"""
    parser = MinerUParser()
    
    print("\n" + "=" * 60)
    print("TESTING IMAGE EXTRACTION")
    print("=" * 60)
    
    # Test 1: Image with path
    print("\n1. Testing image with path:")
    image_item1 = {
        "image_path": "/tmp/image1.png",
        "caption": "Figure 1: Sample chart",
        "alt_text": "A bar chart showing sales"
    }
    image1 = parser._extract_image_from_item(image_item1)
    if image1:
        print(f"   ✅ Extracted image: {image1.name}")
        print(f"      Alt text: {image1.alt_text}")
    else:
        print("   ❌ Failed to extract image")
    
    # Test 2: Image with URL
    print("\n2. Testing image with URL:")
    image_item2 = {
        "url": "https://example.com/chart.jpg",
        "name": "chart.jpg",
        "caption": "Quarterly results"
    }
    image2 = parser._extract_image_from_item(image_item2)
    if image2:
        print(f"   ✅ Extracted image: {image2.name}")
        print(f"      URL: {image2.url}")
    else:
        print("   ❌ Failed to extract image")
    
    # Test 3: Image with base64 data
    print("\n3. Testing image with base64 data:")
    image_item3 = {
        "image_data": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
        "name": "embedded.png",
        "text": "Embedded image"
    }
    image3 = parser._extract_image_from_item(image_item3)
    if image3:
        print(f"   ✅ Extracted image: {image3.name}")
        print(f"      Has base64 data: {bool(image3.base64_data)}")
    else:
        print("   ❌ Failed to extract image")
    
    # Test 4: Image with alternative field names
    print("\n4. Testing image with alternative fields:")
    image_item4 = {
        "img_path": "/tmp/figure.jpg",
        "caption": "Scientific diagram"
    }
    image4 = parser._extract_image_from_item(image_item4)
    if image4:
        print(f"   ✅ Extracted image: {image4.name}")
    else:
        print("   ❌ Failed to extract image")


async def test_full_parsing():
    """Test full page parsing with tables and images"""
    parser = MinerUParser()
    
    print("\n" + "=" * 60)
    print("TESTING FULL PAGE PARSING")
    print("=" * 60)
    
    # Create test data
    test_data = create_test_data()
    
    # Process the page
    page = parser._process_page_content(
        page_no=1,
        items=test_data["pages"][0]["items"]
    )
    
    print(f"\nProcessed page {page.page_number}:")
    print(f"  - Raw text length: {len(page.raw_text)} chars")
    print(f"  - Paragraphs: {len(page.paragraphs)}")
    print(f"  - Tables: {len(page.tables)}")
    print(f"  - Images: {len(page.images)}")
    
    if page.tables:
        print("\n  Tables found:")
        for i, table in enumerate(page.tables, 1):
            print(f"    {i}. {table.title or 'Untitled'}")
            print(f"       Headers: {table.headers}")
            print(f"       Data rows: {len(table.rows)}")
    
    if page.images:
        print("\n  Images found:")
        for i, image in enumerate(page.images, 1):
            print(f"    {i}. {image.name}")
            if image.url:
                print(f"       URL: {image.url}")
            if image.alt_text:
                print(f"       Alt: {image.alt_text}")


def main():
    """Run all tests"""
    print("🔍 MinerU Table and Image Extraction Tests")
    print("=" * 60)
    
    # Test individual extraction methods
    test_table_extraction()
    test_image_extraction()
    
    # Test full page parsing
    asyncio.run(test_full_parsing())
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()