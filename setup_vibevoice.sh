#!/bin/bash

# VibeVoice Setup Script
# This script sets up the actual VibeVoice model from Microsoft's repository

echo "=========================================="
echo "VibeVoice TTS Setup"
echo "=========================================="

# 1. Create workspace
VIBEVOICE_DIR="$HOME/vibevoice_workspace"
echo "Creating workspace at: $VIBEVOICE_DIR"
mkdir -p "$VIBEVOICE_DIR"
cd "$VIBEVOICE_DIR"

# 2. Clone VibeVoice repository
if [ ! -d "VibeVoice" ]; then
    echo "Cloning VibeVoice repository..."
    git clone https://github.com/microsoft/VibeVoice.git
else
    echo "VibeVoice repository already exists, updating..."
    cd VibeVoice
    git pull
    cd ..
fi

cd VibeVoice

# 3. Install dependencies
echo "Installing dependencies..."
pip install -e . -i https://mirrors.aliyun.com/pypi/simple/

# 4. Install ffmpeg (required for audio processing)
if ! command -v ffmpeg &> /dev/null; then
    echo "Installing ffmpeg..."
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        brew install ffmpeg
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        sudo apt update && sudo apt install ffmpeg -y
    else
        echo "Please install ffmpeg manually"
    fi
else
    echo "ffmpeg is already installed"
fi

# 5. Download models (this will happen automatically on first use)
echo "Models will be downloaded automatically from Hugging Face on first use:"
echo "  - microsoft/VibeVoice-1.5B (smaller, faster)"
echo "  - microsoft/VibeVoice-Large (better quality)"

# 6. Create example script
cat > test_vibevoice.py << 'EOF'
#!/usr/bin/env python3
"""Test VibeVoice TTS"""

import subprocess
import sys
from pathlib import Path

def test_vibevoice():
    # Create test text file
    test_text = "Hello! This is a test of the VibeVoice text-to-speech system. It can generate natural sounding speech."
    
    with open("test_input.txt", "w") as f:
        f.write(test_text)
    
    # Run VibeVoice inference
    cmd = [
        sys.executable,
        "demo/inference_from_file.py",
        "--model_path", "microsoft/VibeVoice-1.5B",
        "--txt_path", "test_input.txt",
        "--speaker_names", "Alice"
    ]
    
    print("Running VibeVoice...")
    print(" ".join(cmd))
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("Success! Check the output folder for generated audio.")
        print(result.stdout)
    else:
        print("Error:")
        print(result.stderr)

if __name__ == "__main__":
    test_vibevoice()
EOF

chmod +x test_vibevoice.py

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "To test VibeVoice:"
echo "  cd $VIBEVOICE_DIR/VibeVoice"
echo "  python test_vibevoice.py"
echo ""
echo "To run the Gradio demo:"
echo "  cd $VIBEVOICE_DIR/VibeVoice"
echo "  python demo/gradio_demo.py --model_path microsoft/VibeVoice-1.5B --share"
echo ""
echo "For API integration, use the inference script:"
echo "  python demo/inference_from_file.py --model_path microsoft/VibeVoice-1.5B --txt_path input.txt --speaker_names Alice"
echo ""