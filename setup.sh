#!/bin/bash

# TeamCity Slack Reporter - Setup Script
# This script helps to set up and test the reporter

set -e

echo "TeamCity Slack Reporter Setup"
echo "=============================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | grep -Po '(?<=Python )\d+\.\d+')
required_version="3.8"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" = "$required_version" ]; then
    echo "✅ Python $python_version is installed (minimum required: $required_version)"
else
    echo "❌ Python $python_version is too old. Please install Python $required_version or higher."
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "ℹ️ Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Dependencies installed"

# Check environment variables
echo ""
echo "Checking environment variables..."
echo ""

missing_vars=()

if [ -z "$TEAMCITY_URL" ]; then
    missing_vars+=("TEAMCITY_URL")
fi

if [ -z "$TEAMCITY_TOKEN" ]; then
    missing_vars+=("TEAMCITY_TOKEN")
fi

if [ -z "$SLACK_BOT_TOKEN" ]; then
    missing_vars+=("SLACK_BOT_TOKEN")
fi

if [ ${#missing_vars[@]} -eq 0 ]; then
    echo "✅ All required environment variables are set"
else
    echo "❌ Missing required environment variables:"
    for var in "${missing_vars[@]}"; do
        echo "  - $var"
    done
    echo ""
    echo "Please set them before running the reporter:"
    echo "  export TEAMCITY_URL=https://your-teamcity-url.com"
    echo "  export TEAMCITY_TOKEN=your_token_here"
    echo "  export SLACK_BOT_TOKEN=xoxb-your-bot-token"
fi

echo ""
echo "=============================="
echo "Setup complete!"
echo ""
echo "To run the reporter:"
echo "  cd src"
echo "  python main.py"
echo ""
echo "To run in TeamCity, import teamcity_build_config.xml"
