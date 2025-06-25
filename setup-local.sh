#!/bin/bash

# Local development setup script for main-backend
# This script sets up the environment using requirements-local.txt to avoid Git submodule issues

echo "Setting up main-backend for local development..."

# Check if we're in the right directory
if [ ! -f "requirements-local.txt" ]; then
    echo "Error: requirements-local.txt not found. Please run this script from the main-backend directory."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3.11 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies from local requirements
echo "Installing dependencies from requirements-local.txt..."
pip install -r requirements-local.txt

echo "Setup complete! You can now run the application with:"
echo "   source venv/bin/activate"
echo "   uvicorn src.main:app --reload" 