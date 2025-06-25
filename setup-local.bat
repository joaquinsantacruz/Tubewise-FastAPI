@echo off

REM Local development setup script for main-backend (Windows)
REM This script sets up the environment using requirements-local.txt to avoid Git submodule issues

echo Setting up main-backend for local development...

REM Check if we're in the right directory
if not exist "requirements-local.txt" (
    echo Error: requirements-local.txt not found. Please run this script from the main-backend directory.
    pause
    exit /b 1
)

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies from local requirements
echo Installing dependencies from requirements-local.txt...
pip install -r requirements-local.txt

echo Setup complete! You can now run the application with:
echo.
echo For Command Prompt:
echo    venv\Scripts\activate.bat
echo    uvicorn src.main:app --reload
echo.
echo For PowerShell:
echo    .\venv\Scripts\Activate.ps1
echo    uvicorn src.main:app --reload
echo.
echo Note: If you get execution policy errors in PowerShell, run:
echo    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

pause 