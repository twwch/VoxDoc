#!/usr/bin/env python3
"""Test VibeVoice Native Integration"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.vibevoice_native import VibeVoiceNativeParser


async def test_vibevoice_native():
    """Test VibeVoice native integration"""
    
    print("=" * 60)
    print("VIBEVOICE NATIVE INTEGRATION TEST")
    print("=" * 60)
    
    # Initialize parser
    config = {
        "model_path": "microsoft/VibeVoice-1.5B",
        "output_dir": "/tmp/vibevoice_output",
        "voices_dir": "~/vibevoice_workspace/VibeVoice/demo/voices"
    }
    
    parser = VibeVoiceNativeParser(config)
    
    # Test 1: Check availability
    print("\n1. CHECKING AVAILABILITY")
    print("-" * 40)
    is_available = parser.is_available()
    print(f"VibeVoice available: {is_available}")
    
    if not is_available:
        print("\n⚠️  VibeVoice not installed!")
        print("Please install VibeVoice:")
        print("  1. git clone https://github.com/microsoft/VibeVoice.git")
        print("  2. cd VibeVoice")
        print("  3. pip install -e .")
        return
    
    # Test 2: Check device
    print("\n2. DEVICE CONFIGURATION")
    print("-" * 40)
    print(f"Device: {parser.device}")
    print(f"Dtype: {parser.dtype}")
    print(f"Attention: {parser.attn_implementation}")
    
    # Test 3: Generate speech
    print("\n3. GENERATING SPEECH")
    print("-" * 40)
    
    test_cases = [
        {
            "text": "Hello! This is VibeVoice native integration test.",
            "speaker_id": 0,
            "language": "en"
        },
        {
            "text": "I'm using the model directly without subprocess calls.",
            "speaker_id": 1,
            "language": "en"
        },
        {
            "text": "你好！这是原生集成测试。",
            "speaker_id": 0,
            "language": "zh"
        }
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\nTest {i}:")
        print(f"  Text: {test['text']}")
        print(f"  Speaker: {test['speaker_id']}")
        print(f"  Language: {test['language']}")
        
        try:
            print("  Loading model (first run will download ~3GB)...")
            result = await parser.generate_speech(
                text=test['text'],
                speaker_id=test['speaker_id'],
                language=test['language'],
                cfg_scale=1.3
            )
            
            print(f"  ✓ Success!")
            print(f"    File: {result['filename']}")
            print(f"    Size: {result['file_size']:,} bytes")
            print(f"    Duration: {result['duration']:.2f}s")
            print(f"    Generation time: {result['generation_time']:.2f}s")
            print(f"    RTF: {result['rtf']:.2f}x")
            print(f"    Device: {result['device']}")
            
        except Exception as e:
            print(f"  ✗ Error: {e}")
            import traceback
            traceback.print_exc()
    
    # Test 4: Binary generation
    print("\n4. BINARY GENERATION TEST")
    print("-" * 40)
    
    try:
        result = await parser.generate_speech_binary(
            text="This test returns binary audio data directly.",
            speaker_id=2,
            language="en"
        )
        
        print(f"✓ Binary generation successful")
        print(f"  Audio size: {len(result['audio_data']):,} bytes")
        print(f"  Duration: {result['duration']:.2f}s")
        print(f"  Speaker: {result['speaker_name']}")
        
    except Exception as e:
        print(f"✗ Error: {e}")
    
    print("\n" + "=" * 60)
    print("PERFORMANCE NOTES")
    print("=" * 60)
    print("""
    RTF (Real Time Factor) indicates generation speed:
    - RTF < 1.0: Faster than real-time (good!)
    - RTF = 1.0: Real-time generation
    - RTF > 1.0: Slower than real-time
    
    GPU acceleration significantly improves RTF.
    First generation is slower due to model loading.
    """)


if __name__ == "__main__":
    asyncio.run(test_vibevoice_native())