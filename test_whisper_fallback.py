#!/usr/bin/env python
"""Test WhisperX to WhisperASR fallback mechanism"""

import asyncio
import logging
from pathlib import Path
from app.core.parsers.factory import ParserFactory
from app.core.parsers.parser_config import ParserConfig
from app.core.services.pipeline_service import PipelineParserService
from app.models.request import ParserType, ParseRequest

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_parser_availability():
    """Test which audio/video parsers are available"""
    print("\n" + "="*60)
    print("Testing Audio/Video Parser Availability")
    print("="*60)
    
    # Test WhisperX availability
    try:
        whisperx_parser = ParserFactory.get_parser_unchecked(ParserType.WHISPERX)
        if whisperx_parser:
            whisperx_available = whisperx_parser.is_available()
            print(f"✓ WhisperX available: {whisperx_available}")
        else:
            print(f"✗ WhisperX parser not registered")
            whisperx_available = False
    except Exception as e:
        print(f"✗ WhisperX error: {e}")
        whisperx_available = False
    
    # Test WhisperASR availability
    try:
        whisperasr_parser = ParserFactory.get_parser_unchecked(ParserType.WHISPERASR)
        if whisperasr_parser:
            whisperasr_available = whisperasr_parser.is_available()
            print(f"✓ WhisperASR available: {whisperasr_available}")
        else:
            print(f"✗ WhisperASR parser not registered")
            whisperasr_available = False
    except Exception as e:
        print(f"✗ WhisperASR error: {e}")
        whisperasr_available = False
    
    return whisperx_available, whisperasr_available

def test_pipeline_configuration():
    """Test pipeline configuration for audio/video files"""
    print("\n" + "="*60)
    print("Testing Pipeline Configuration")
    print("="*60)
    
    audio_extensions = ['.mp3', '.wav', '.m4a', '.flac', '.ogg']
    video_extensions = ['.mp4', '.avi', '.mkv', '.mov', '.wmv']
    
    print("\nAudio File Pipeline:")
    for ext in audio_extensions:
        parsers = ParserConfig.get_parsers_for_extension(ext)
        print(f"  {ext}: {[str(p) for p in parsers]}")
    
    print("\nVideo File Pipeline:")
    for ext in video_extensions:
        parsers = ParserConfig.get_parsers_for_extension(ext)
        print(f"  {ext}: {[str(p) for p in parsers]}")
    
    # Test pipeline service configuration
    pipeline_service = PipelineParserService()
    pipeline_order = pipeline_service.get_pipeline_order()
    print("\nPipeline Service Configuration:")
    print(f"  Audio/Video: {pipeline_order.get('audio/video', [])}")

async def test_parser_fallback(test_file_path: str = None):
    """Test parser fallback with an actual audio file"""
    print("\n" + "="*60)
    print("Testing Parser Fallback Mechanism")
    print("="*60)
    
    if not test_file_path:
        print("No test file provided. Please provide an audio/video file path to test fallback.")
        print("Example: python test_whisper_fallback.py /path/to/audio.mp3")
        return
    
    file_path = Path(test_file_path)
    if not file_path.exists():
        print(f"✗ File not found: {file_path}")
        return
    
    print(f"\nTesting with file: {file_path}")
    print(f"File extension: {file_path.suffix}")
    
    # Test direct WhisperX parsing
    print("\n1. Testing direct WhisperX parsing:")
    try:
        whisperx_parser = ParserFactory.get_parser(ParserType.WHISPERX)
        if whisperx_parser.is_available():
            result = await whisperx_parser.parse(file_path)
            print(f"   ✓ WhisperX parsed successfully")
            print(f"   Parser used: {result.document_metadata.parser_used}")
        else:
            print("   ✗ WhisperX not available")
    except Exception as e:
        print(f"   ✗ WhisperX failed: {e}")
    
    # Test direct WhisperASR parsing
    print("\n2. Testing direct WhisperASR parsing:")
    try:
        whisperasr_parser = ParserFactory.get_parser(ParserType.WHISPERASR)
        if whisperasr_parser.is_available():
            result = await whisperasr_parser.parse(file_path)
            print(f"   ✓ WhisperASR parsed successfully")
            print(f"   Parser used: {result.document_metadata.parser_used}")
            
            # Show some content
            if result.pages:
                page = result.pages[0]
                if page.raw_text:
                    print(f"   First 200 chars: {page.raw_text[:200]}...")
        else:
            print("   ✗ WhisperASR not available")
    except Exception as e:
        print(f"   ✗ WhisperASR failed: {e}")
    
    # Test pipeline fallback
    print("\n3. Testing pipeline fallback mechanism:")
    try:
        # Create a mock request
        request = ParseRequest(
            url="http://example.com/test.mp3",  # Mock URL
            parser_type=ParserType.AUTO
        )
        
        # Get pipeline for audio file
        pipeline = ParserConfig.get_parsers_for_extension(file_path.suffix)
        print(f"   Pipeline for {file_path.suffix}: {[str(p) for p in pipeline]}")
        
        # Try each parser in the pipeline
        for parser_type in pipeline:
            try:
                parser = ParserFactory.get_parser(parser_type)
                if parser.is_available():
                    print(f"   → Trying {parser_type}...")
                    result = await parser.parse(file_path)
                    print(f"   ✓ Success with {parser_type}")
                    break
                else:
                    print(f"   → {parser_type} not available, trying next...")
            except Exception as e:
                print(f"   → {parser_type} failed: {e}, trying next...")
    except Exception as e:
        print(f"   ✗ Pipeline test failed: {e}")

def main():
    """Main test function"""
    import sys
    
    print("\n" + "="*60)
    print("WhisperX to WhisperASR Fallback Test Suite")
    print("="*60)
    
    # Test parser availability
    whisperx_available, whisperasr_available = test_parser_availability()
    
    # Test pipeline configuration
    test_pipeline_configuration()
    
    # Test with actual file if provided
    if len(sys.argv) > 1:
        test_file = sys.argv[1]
        asyncio.run(test_parser_fallback(test_file))
    else:
        print("\n" + "="*60)
        print("To test with an actual file, run:")
        print("python test_whisper_fallback.py /path/to/audio_or_video_file")
        print("="*60)
    
    # Summary
    print("\n" + "="*60)
    print("Summary")
    print("="*60)
    if not whisperx_available and whisperasr_available:
        print("✓ Fallback mechanism ready: WhisperX not available, WhisperASR will be used")
    elif whisperx_available and whisperasr_available:
        print("✓ Both parsers available: WhisperX will be used first, WhisperASR as fallback")
    elif whisperx_available and not whisperasr_available:
        print("⚠ Only WhisperX available: No fallback available")
    else:
        print("✗ No audio/video parsers available")

if __name__ == "__main__":
    main()