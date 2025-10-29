# VibeVoice TTS Setup Guide

## ⚠️ Important Note

VibeVoice is **NOT** a standard Hugging Face transformers model. It requires its own specialized codebase and cannot be loaded directly through the transformers library.

## Quick Setup

### Option 1: Automated Setup (Recommended)

```bash
# Run the setup script
chmod +x setup_vibevoice.sh
./setup_vibevoice.sh
```

### Option 2: Manual Setup

```bash
# 1. Create workspace
mkdir -p ~/vibevoice_workspace
cd ~/vibevoice_workspace

# 2. Clone VibeVoice repository
git clone https://github.com/microsoft/VibeVoice.git
cd VibeVoice

# 3. Install dependencies
pip install -r requirements.txt

# 4. Install ffmpeg (required)
# macOS
brew install ffmpeg
# Linux
sudo apt update && sudo apt install ffmpeg -y
```

## Using VibeVoice

### 1. Command Line Interface

```bash
cd ~/vibevoice_workspace/VibeVoice

# Single speaker
python demo/inference_from_file.py \
  --model_path microsoft/VibeVoice-1.5B \
  --txt_path input.txt \
  --speaker_names Alice

# Multiple speakers (up to 4)
python demo/inference_from_file.py \
  --model_path microsoft/VibeVoice-1.5B \
  --txt_path dialogue.txt \
  --speaker_names Alice Bob Charlie Diana
```

### 2. Gradio Web Interface

```bash
cd ~/vibevoice_workspace/VibeVoice

# Start web interface
python demo/gradio_demo.py \
  --model_path microsoft/VibeVoice-1.5B \
  --share
```

### 3. Python Integration

```python
#!/usr/bin/env python3
import subprocess
import tempfile
from pathlib import Path

def generate_speech(text, speaker="Alice", model="microsoft/VibeVoice-1.5B"):
    """Generate speech using VibeVoice"""
    
    # Write text to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(text)
        txt_path = f.name
    
    # Run VibeVoice
    cmd = [
        "python", "demo/inference_from_file.py",
        "--model_path", model,
        "--txt_path", txt_path,
        "--speaker_names", speaker
    ]
    
    result = subprocess.run(
        cmd,
        cwd="~/vibevoice_workspace/VibeVoice",
        capture_output=True,
        text=True
    )
    
    # Clean up
    Path(txt_path).unlink()
    
    if result.returncode == 0:
        # Audio files are saved in the output directory
        return "Success! Check output directory for audio files."
    else:
        raise Exception(f"VibeVoice error: {result.stderr}")

# Example usage
text = "Hello! This is VibeVoice speaking."
generate_speech(text, speaker="Alice")
```

## Input Format for Multi-Speaker

For multi-speaker dialogue, format your text file like this:

```
Alice: Hello, how are you today?
Bob: I'm doing great, thanks for asking!
Alice: That's wonderful to hear.
Charlie: Hey everyone, what's going on?
```

## Available Models

1. **VibeVoice-1.5B** (Recommended for speed)
   - Faster inference
   - Lower memory requirements (~3GB)
   - Good quality

2. **VibeVoice-Large** (Better quality)
   - Higher quality output
   - Slower inference
   - Higher memory requirements (~7GB)

## Speaker Voices

VibeVoice supports up to 4 distinct speakers. You can name them anything:
- Default names: Alice, Bob, Charlie, Diana
- Custom names: Speaker1, John, Mary, etc.

## System Requirements

### Minimum
- Python 3.8+
- 8GB RAM
- 4GB disk space
- CPU only (slower)

### Recommended
- Python 3.8+
- 16GB RAM
- NVIDIA GPU with 8GB VRAM
- CUDA 11.8+
- 10GB disk space

## API Integration for Parser Service

Since VibeVoice cannot be loaded through transformers, here's how to integrate it with your parser service:

### Wrapper Service Approach

```python
# app/core/parsers/vibevoice_wrapper.py
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any

class VibeVoiceWrapper:
    """Wrapper for VibeVoice TTS using subprocess"""
    
    def __init__(self, vibevoice_path="~/vibevoice_workspace/VibeVoice"):
        self.vibevoice_path = Path(vibevoice_path).expanduser()
        self.model = "microsoft/VibeVoice-1.5B"
    
    async def generate_speech(
        self,
        text: str,
        speaker: str = "Alice",
        output_dir: str = "/tmp/vibevoice_output"
    ) -> Dict[str, Any]:
        """Generate speech using VibeVoice subprocess"""
        
        # Ensure output directory exists
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # Write text to temporary file
        with tempfile.NamedTemporaryFile(
            mode='w', 
            suffix='.txt', 
            delete=False
        ) as f:
            f.write(text)
            txt_path = f.name
        
        # Prepare command
        cmd = [
            "python", "demo/inference_from_file.py",
            "--model_path", self.model,
            "--txt_path", txt_path,
            "--speaker_names", speaker,
            "--output_dir", output_dir
        ]
        
        # Run VibeVoice
        result = subprocess.run(
            cmd,
            cwd=str(self.vibevoice_path),
            capture_output=True,
            text=True
        )
        
        # Clean up input file
        Path(txt_path).unlink()
        
        if result.returncode != 0:
            raise Exception(f"VibeVoice failed: {result.stderr}")
        
        # Find generated audio file
        output_files = list(Path(output_dir).glob("*.wav"))
        if not output_files:
            raise Exception("No audio file generated")
        
        latest_file = max(output_files, key=lambda f: f.stat().st_mtime)
        
        return {
            "file_path": str(latest_file),
            "speaker": speaker,
            "text_length": len(text),
            "model": self.model
        }
```

## Troubleshooting

### Error: "model type vibevoice but Transformers does not recognize"
- This is expected! VibeVoice is not a standard transformers model
- You must use the official VibeVoice repository

### Error: "ffmpeg not found"
- Install ffmpeg: `brew install ffmpeg` (macOS) or `apt install ffmpeg` (Linux)

### Out of Memory
- Use VibeVoice-1.5B instead of Large model
- Reduce text length
- Use CPU inference (slower but uses less memory)

### Slow Generation
- Use GPU if available
- Use VibeVoice-1.5B for faster inference
- Reduce text length

## Docker Deployment

```dockerfile
FROM nvidia/cuda:11.8.0-base-ubuntu22.04

# Install Python and dependencies
RUN apt-get update && apt-get install -y \
    python3.10 \
    python3-pip \
    git \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Clone VibeVoice
RUN git clone https://github.com/microsoft/VibeVoice.git /app/VibeVoice

WORKDIR /app/VibeVoice

# Install Python packages
RUN pip3 install -r requirements.txt

# Download model during build (optional)
RUN python3 -c "from huggingface_hub import snapshot_download; snapshot_download('microsoft/VibeVoice-1.5B')"

# Run Gradio demo by default
CMD ["python3", "demo/gradio_demo.py", "--model_path", "microsoft/VibeVoice-1.5B", "--share"]
```

## Notes

1. **First Run**: The model will be automatically downloaded from Hugging Face on first use (~3GB for 1.5B model)

2. **Output Location**: Generated audio files are saved in the `output` directory by default

3. **Audio Format**: Output is in WAV format by default

4. **Processing Time**: Expect ~5-10 seconds for short texts on GPU, longer on CPU

5. **Quality**: VibeVoice produces high-quality, natural-sounding speech comparable to commercial TTS services

## Resources

- [GitHub Repository](https://github.com/microsoft/VibeVoice)
- [Hugging Face Model - 1.5B](https://huggingface.co/microsoft/VibeVoice-1.5B)
- [Hugging Face Model - Large](https://huggingface.co/microsoft/VibeVoice-Large)
- [Technical Paper](https://arxiv.org/abs/vibevoice)
- [Demo Page](https://microsoft.github.io/VibeVoice/)