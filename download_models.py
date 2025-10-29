#!/usr/bin/env python3
"""Download required models for VibeVoice"""

print("Downloading required models for VibeVoice...")
print("This may take a while on first run...")

# Download Qwen2.5-1.5B tokenizer
print("\n1. Downloading Qwen2.5-1.5B tokenizer...")
from transformers import AutoTokenizer
tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B")
print("✓ Qwen tokenizer downloaded")

# Download VibeVoice model
print("\n2. Downloading VibeVoice-1.5B model (~3GB)...")
from huggingface_hub import snapshot_download
model_path = snapshot_download("microsoft/VibeVoice-1.5B")
print(f"✓ VibeVoice model downloaded to: {model_path}")

print("\n✅ All models downloaded successfully!")
print("You can now use the TTS API.")