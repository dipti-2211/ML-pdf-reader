#!/bin/bash

# 🚀 Ajay's DSA Notes Intelligence System - Quick Start Script

echo "🧠 Ajay's DSA Notes Intelligence System"
echo "========================================"

# Check if we're in the right directory
if [ ! -f "main.py" ]; then
    echo "❌ Error: main.py not found. Please run this script from the backend directory."
    exit 1
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Environment file not found. Creating from template..."
    if [ -f ".env.template" ]; then
        cp .env.template .env
        echo "✅ Created .env file from template"
        echo "📝 Please edit .env file and add your API keys before continuing"
        echo ""
        echo "Required API keys:"
        echo "  - GOOGLE_API_KEY: Get from https://makersuite.google.com/app/apikey"
        echo "  - PINECONE_API_KEY: Get from https://www.pinecone.io/"
        echo "  - PINECONE_ENVIRONMENT: Your Pinecone environment"
        echo ""
        echo "After adding your keys, run this script again."
        exit 0
    else
        echo "❌ Error: .env.template not found"
        exit 1
    fi
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "🐍 Creating Python virtual environment..."
    python -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install/upgrade dependencies
echo "📦 Installing/updating dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "🔍 Checking environment configuration..."

# Check if required environment variables are set in .env
check_env_var() {
    local var_name=$1
    local var_value=$(grep "^$var_name=" .env | cut -d'=' -f2)
    
    if [ -z "$var_value" ] || [ "$var_value" = "your_${var_name,,}_here" ] || [ "$var_value" = "your_actual_${var_name,,}_here" ]; then
        echo "❌ $var_name not properly configured in .env"
        return 1
    else
        echo "✅ $var_name configured"
        return 0
    fi
}

# Check all required environment variables
all_configured=true

if ! check_env_var "GOOGLE_API_KEY"; then
    all_configured=false
fi

if ! check_env_var "PINECONE_API_KEY"; then
    all_configured=false
fi

if ! check_env_var "PINECONE_ENVIRONMENT"; then
    all_configured=false
fi

if [ "$all_configured" = false ]; then
    echo ""
    echo "❌ Some environment variables are not configured properly."
    echo "📝 Please edit the .env file and add your actual API keys."
    echo ""
    echo "📖 Setup Guide:"
    echo "   Google Gemini: https://makersuite.google.com/app/apikey"
    echo "   Pinecone: https://www.pinecone.io/"
    echo ""
    echo "After configuration, run this script again."
    exit 1
fi

echo ""
echo "🎉 All checks passed! Starting the server..."
echo ""
echo "📚 Your DSA Notes Intelligence System will be available at:"
echo "   🌐 Main API: http://localhost:8000"
echo "   📖 Documentation: http://localhost:8000/docs"
echo "   🏥 Health Check: http://localhost:8000/health"
echo ""
echo "🚀 Starting server..."
echo "   Press Ctrl+C to stop"
echo ""

# Start the FastAPI server
python main.py