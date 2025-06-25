# Local development setup script for main-backend (PowerShell)
# This script sets up the environment using requirements-local.txt to avoid Git submodule issues

Write-Host "Setting up main-backend for local development..." -ForegroundColor Green

# Check if we're in the right directory
if (-not (Test-Path "requirements-local.txt")) {
    Write-Host "Error: requirements-local.txt not found. Please run this script from the main-backend directory." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Create virtual environment if it doesn't exist
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Install dependencies from local requirements
Write-Host "Installing dependencies from requirements-local.txt..." -ForegroundColor Yellow
pip install -r requirements-local.txt

Write-Host "Setup complete! You can now run the application with:" -ForegroundColor Green
Write-Host ""
Write-Host "For PowerShell:" -ForegroundColor Cyan
Write-Host "   .\venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "   uvicorn src.main:app --reload" -ForegroundColor White
Write-Host ""
Write-Host "For Command Prompt:" -ForegroundColor Cyan
Write-Host "   venv\Scripts\activate.bat" -ForegroundColor White
Write-Host "   uvicorn src.main:app --reload" -ForegroundColor White
Write-Host ""
Write-Host "Note: If you get execution policy errors, run:" -ForegroundColor Yellow
Write-Host "   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser" -ForegroundColor White

Read-Host "Press Enter to exit" 