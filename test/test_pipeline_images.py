#!/usr/bin/env python3
"""Test pipeline service for image files"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.services.pipeline_service import PipelineParserService
from app.models.request import ParserType
from app.config import get_settings

def test_pipeline_images():
    """Test that pipeline service handles image files correctly"""
    
    print("=" * 60)
    print("PIPELINE SERVICE IMAGE HANDLING TEST")
    print("=" * 60)
    
    # Initialize service
    settings = get_settings()
    config = settings.to_service_config()
    service = PipelineParserService(config)
    
    # Test image files
    image_files = [
        '.png',
        '.jpg', 
        '.jpeg',
        '.gif',
        '.bmp',
        '.tiff',
        '.tif',
        '.webp'
    ]
    
    print("\nImage file pipelines:")
    print("-" * 40)
    
    for ext in image_files:
        test_file = Path(f"test{ext}")
        pipeline = service._get_pipeline_for_file(test_file)
        pipeline_str = " → ".join([str(p) for p in pipeline])
        
        # Check if pipeline is correct
        expected = [ParserType.MINERU, ParserType.TEXTIN]
        if pipeline == expected:
            print(f"✅ {ext:6} : {pipeline_str}")
        else:
            print(f"❌ {ext:6} : {pipeline_str} (expected: MINERU → TEXTIN)")
    
    # Test other file types to ensure they still work
    print("\nOther file type pipelines (for comparison):")
    print("-" * 40)
    
    other_files = {
        '.pdf': [ParserType.PYPDF, ParserType.MINERU, ParserType.TEXTIN],
        '.docx': [ParserType.DOCX, ParserType.MINERU, ParserType.TEXTIN],
        '.xlsx': [ParserType.EXCEL, ParserType.MINERU, ParserType.TEXTIN],
        '.pptx': [ParserType.PPTX, ParserType.MINERU, ParserType.TEXTIN],
        '.mp3': [ParserType.WHISPERX],
        '.mp4': [ParserType.WHISPERX],
    }
    
    for ext, expected in other_files.items():
        test_file = Path(f"test{ext}")
        pipeline = service._get_pipeline_for_file(test_file)
        pipeline_str = " → ".join([str(p) for p in pipeline])
        
        if pipeline == expected:
            print(f"✅ {ext:6} : {pipeline_str}")
        else:
            print(f"❌ {ext:6} : {pipeline_str}")
    
    print("\n" + "=" * 60)
    print("PIPELINE STRATEGY FOR IMAGES:")
    print("=" * 60)
    print("""
    Image files (.png, .jpg, .jpeg, .gif, .bmp, .tiff, .tif, .webp):
    
    1. MinerU (with automatic OCR mode) - Primary parser
       - Uses OCR to extract text from images
       - Auto-switches to OCR mode for image files
       
    2. TextIn - Fallback parser
       - Cloud-based OCR service
       - Used when MinerU fails or is unavailable
       
    This ensures reliable text extraction from image files.
    """)

if __name__ == "__main__":
    test_pipeline_images()
