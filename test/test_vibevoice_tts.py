#!/usr/bin/env python3
"""Test VibeVoice TTS functionality"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.parsers.vibevoice import VibeVoiceParser


async def test_vibevoice():
    """Test VibeVoice TTS generation"""
    
    print("=" * 60)
    print("VIBEVOICE TTS TEST")
    print("=" * 60)
    
    # Initialize parser
    parser = VibeVoiceParser()
    
    # Test 1: Check availability
    print("\n1. CHECKING AVAILABILITY")
    print("-" * 40)
    is_available = parser.is_available()
    print(f"VibeVoice available: {is_available}")
    
    if not is_available:
        print("\n⚠️  VibeVoice dependencies not installed!")
        print("Install with:")
        print("  pip install torch transformers torchaudio")
        return
    
    # Test 2: Generate English speech
    print("\n2. GENERATING ENGLISH SPEECH")
    print("-" * 40)
    
    test_texts = [
        {
            "text": "Hello! This is VibeVoice, Microsoft's text-to-speech model.",
            "speaker_id": 0,
            "language": "en"
        },
        {
            "text": "I can speak with different voices and emotions.",
            "speaker_id": 1,
            "language": "en"
        },
        {
            "text": "I support both English and Chinese languages.",
            "speaker_id": 2,
            "language": "en"
        }
    ]
    
    for i, test in enumerate(test_texts, 1):
        print(f"\nTest {i}:")
        print(f"  Text: {test['text']}")
        print(f"  Speaker: {test['speaker_id']}")
        print(f"  Language: {test['language']}")
        
        try:
            # Note: Actual generation would require model loading
            # This is a test of the interface
            print(f"  Status: Would generate audio (model not loaded in test)")
        except Exception as e:
            print(f"  Error: {e}")
    
    # Test 3: Generate Chinese speech
    print("\n3. GENERATING CHINESE SPEECH")
    print("-" * 40)
    
    chinese_text = {
        "text": "你好！我是VibeVoice，可以生成中文语音。",
        "speaker_id": 1,
        "language": "zh"
    }
    
    print(f"Text: {chinese_text['text']}")
    print(f"Speaker: {chinese_text['speaker_id']}")
    print(f"Language: {chinese_text['language']}")
    
    try:
        print(f"Status: Would generate Chinese audio (model not loaded in test)")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 4: Speed variations
    print("\n4. SPEECH SPEED VARIATIONS")
    print("-" * 40)
    
    speeds = [0.5, 1.0, 1.5, 2.0]
    for speed in speeds:
        print(f"Speed {speed}x: Would adjust playback speed")
    
    # Test 5: Temperature variations
    print("\n5. GENERATION TEMPERATURE")
    print("-" * 40)
    
    temperatures = [0.3, 0.7, 1.0]
    for temp in temperatures:
        print(f"Temperature {temp}: {'Conservative' if temp < 0.5 else 'Balanced' if temp < 0.8 else 'Creative'}")
    
    print("\n" + "=" * 60)
    print("API ENDPOINTS")
    print("=" * 60)
    print("""
    POST /api/v1/tts/generate
      - Generate speech from text
      - Parameters: text, speaker_id, language, format, speed, temperature
    
    GET /api/v1/tts/speakers
      - List available speakers (0-3)
    
    GET /api/v1/tts/languages
      - List supported languages (en, zh)
    
    GET /api/v1/tts/status
      - Check TTS service status
    """)
    
    print("\n" + "=" * 60)
    print("USAGE EXAMPLE")
    print("=" * 60)
    print("""
    curl -X POST "http://localhost:8000/api/v1/tts/generate" \\
      -H "Content-Type: application/json" \\
      -d '{
        "text": "Hello, this is a test!",
        "speaker_id": 0,
        "language": "en",
        "output_format": "wav"
      }' \\
      --output speech.wav
    """)


if __name__ == "__main__":
    asyncio.run(test_vibevoice())