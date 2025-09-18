#!/bin/bash

# Motion Detection System Setup Script
# This script helps set up the motion detection system

echo "🔧 Setting up Motion Detection System..."

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f "config/.env" ]; then
    echo "⚙️ Creating .env configuration file..."
    cp config/.env.example config/.env
    echo "📝 Please edit config/.env with your Google Nest cam details"
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p data/captures
mkdir -p data/models
mkdir -p logs

echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit config/.env with your Google Nest cam URL and credentials"
echo "2. Run the system with: python run.py"
echo "3. Or use VS Code's Run Task: 'Run Motion Detection System'"
echo ""
echo "For testing without a real camera, you can use a test video file or webcam:"
echo "Set NEST_CAM_URL=0 in .env to use your default webcam"
