#!/bin/bash

set -e

# Get project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

# Check if python is available
if ! command -v python3 &> /dev/null; then
    echo 'Error: python3 was not found in PATH. Install Python 3 and ensure it is on PATH.'
    exit 1
fi

# Check if requirements.txt exists
if [ ! -f "$PROJECT_ROOT/requirements.txt" ]; then
    echo 'Error: requirements.txt not found in project root.'
    exit 1
fi

# Create virtual environment if it doesn't exist
VENV_DIR="$PROJECT_ROOT/venv"
if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
fi

# Check if virtual environment activate script exists
ACTIVATE_SCRIPT="$VENV_DIR/bin/activate"
if [ ! -f "$ACTIVATE_SCRIPT" ]; then
    echo "Error: Virtualenv activate script not found at: $ACTIVATE_SCRIPT"
    exit 1
fi

# Activate virtual environment
source "$ACTIVATE_SCRIPT"

# Check if virtual environment python exists
VENV_PYTHON="$VENV_DIR/bin/python"
if [ ! -f "$VENV_PYTHON" ]; then
    echo "Error: Virtualenv python not found at: $VENV_PYTHON"
    exit 1
fi

# Install/upgrade pip and requirements
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Check if pm2 is available
if ! command -v pm2 &> /dev/null; then
    echo 'Error: pm2 was not found in PATH. Install Node.js then run: npm i -g pm2'
    exit 1
fi

# Stop and delete existing process if running
pm2 stop Shree-Bhagwati-BE 2>/dev/null || true
pm2 delete Shree-Bhagwati-BE 2>/dev/null || true

# Start the application
pm2 start ecosystem.config.cjs
pm2 save
pm2 status
