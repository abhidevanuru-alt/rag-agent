#!/bin/bash

# RAG Agent Quick Start Script
# This script sets up and runs the RAG Agent system

set -e

echo "🤖 RAG Agent - Quick Start Setup"
echo "=================================="
echo ""

# Check Python version
echo "📌 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🚀 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file..."
    cp .env.example .env
    echo "   Created .env file. Please review and update as needed."
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p data/raw data/processed embeddings vectorstore logs

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "==========="
echo ""
echo "1. Start Ollama (if using local models):"
echo "   ollama serve"
echo ""
echo "2. In a new terminal, start the API server:"
echo "   cd api"
echo "   uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "3. In another terminal, start the Streamlit UI:"
echo "   cd ui"
echo "   streamlit run app.py"
echo ""
echo "4. Open your browser and go to:"
echo "   - Web UI: http://localhost:8501"
echo "   - API Docs: http://localhost:8000/docs"
echo ""
echo "📚 For more information, see README.md"
echo ""
