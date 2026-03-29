#!/bin/bash
# Video Post-Production Kit — Quick Setup
# Run: bash setup.sh

set -e

echo "🎬 Video Post-Production Kit Setup"
echo "==================================="
echo ""

# 1. Check FFmpeg
if command -v ffmpeg &> /dev/null; then
    echo "✅ FFmpeg: $(ffmpeg -version | head -1)"
else
    echo "❌ FFmpeg not found."
    echo "   Install: brew install ffmpeg  (macOS)"
    echo "   Or: sudo apt install ffmpeg   (Ubuntu)"
    exit 1
fi

# 2. Check Python
if command -v python3 &> /dev/null; then
    echo "✅ Python: $(python3 --version)"
else
    echo "❌ Python 3 not found."
    exit 1
fi

# 3. Install Whisper
echo ""
echo "📦 Installing Whisper (speech recognition)..."
pip3 install openai-whisper
echo "✅ Whisper installed"

# 4. Check Node.js (for Remotion)
if command -v node &> /dev/null; then
    echo "✅ Node.js: $(node --version)"
else
    echo "⚠️  Node.js not found (needed for Remotion)"
    echo "   Install: https://nodejs.org/"
fi

# 5. Download Whisper medium model
echo ""
echo "📥 Pre-downloading Whisper medium model (for Chinese)..."
echo "   This may take a few minutes on first run."
python3 -c "import whisper; whisper.load_model('medium')" 2>/dev/null || echo "   Model will download on first use."

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Quick start:"
echo "  1. Edit scripts/auto_edit.py config section"
echo "  2. Run: python3 scripts/auto_edit.py"
echo "  3. Run: whisper cam_clean_louder.mp4 --model medium --language zh --output_format srt"
echo "  4. Run: python3 scripts/format_srt.py input.srt output.srt"
echo "  5. Copy templates/remotion-pip-layout.tsx to your Remotion project"
