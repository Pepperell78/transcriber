#!/bin/bash
# Setup script for Audio Transcription Tool

set -e

echo "🎵 Audio Transcription Tool Setup"
echo "=================================="

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
REQUIRED_VERSION="3.8"

if [[ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]]; then
    echo "❌ Python 3.8+ required. Found: $PYTHON_VERSION"
    exit 1
else
    echo "✅ Python version: $PYTHON_VERSION"
fi

# Install Python dependencies
echo ""
echo "📦 Installing Python dependencies..."
pip3 install -r requirements.txt

# Check/Install ffmpeg
echo ""
echo "🔧 Checking ffmpeg installation..."

if command -v ffmpeg &> /dev/null; then
    echo "✅ ffmpeg is already installed"
    ffmpeg -version | head -1
else
    echo "❌ ffmpeg not found. Installing..."
    
    # Detect OS and install accordingly
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            brew install ffmpeg
        else
            echo "❌ Homebrew not found. Please install Homebrew first:"
            echo "   /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
            echo "   Then run: brew install ffmpeg"
            exit 1
        fi
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        if command -v apt-get &> /dev/null; then
            sudo apt-get update
            sudo apt-get install -y ffmpeg
        elif command -v yum &> /dev/null; then
            sudo yum install -y ffmpeg
        else
            echo "❌ Could not detect package manager. Please install ffmpeg manually."
            exit 1
        fi
    else
        echo "❌ Unsupported OS: $OSTYPE"
        echo "Please install ffmpeg manually: https://ffmpeg.org/download.html"
        exit 1
    fi
fi

# Create directories
echo ""
echo "📁 Creating directories..."
mkdir -p input output
echo "✅ Created input/ and output/ directories"

# Environment check
echo ""
echo "🔑 Environment setup..."
if [[ -z "${OPENAI_API_KEY}" ]]; then
    echo "⚠️  OPENAI_API_KEY not set. You'll need to set this before running:"
    echo "   export OPENAI_API_KEY='your-api-key-here'"
else
    echo "✅ OPENAI_API_KEY is set"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Usage:"
echo "  • Place audio files in the input/ directory"
echo "  • Run: python3 transcribe.py"
echo "  • Or process a single file: python3 transcribe.py --file input/myfile.mp3"
echo ""
echo "Supported formats: .mp3, .m4a, .wav, .ogg, .flac, .webm, .mp4"