# Quick Start Guide

## Get Started in 3 Steps

### 1. Clone and Setup
```bash
git clone https://github.com/Tubewise-OU/tubewise-backend.git
cd tubewise-backend
git submodule update --init --recursive
cd services/main-backend
```

### 2. Run Setup Script
**Linux/Mac:**
```bash
./setup-local.sh
```

**Windows (Command Prompt):**
```bash
setup-local.bat
```

**Windows (PowerShell):**
```powershell
.\setup-local.ps1
```

### 3. Start Development
```bash
# Activate virtual environment (if not already active)
# Linux/Mac:
source venv/bin/activate

# Windows (Command Prompt):
venv\Scripts\activate.bat

# Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# Start the server
uvicorn src.main:app --reload
```

Visit `http://localhost:8000/docs` to see the API documentation.

## Important Notes

- Use `requirements-local.txt` for local development
- Use setup scripts to avoid Git submodule issues
- Don't use `requirements.txt` locally (causes submodule artifacts)
- Changes to `../../common/` are immediately available locally
- Always activate virtual environment before running commands

## Common Commands

```bash
# Run tests
pytest

# Database migrations
alembic upgrade head

# Format code
black src/

# Check API docs
curl http://localhost:8000/health
```

## Troubleshooting

**Problem**: `.gitmodules` file in `src/tubewise-common/`
**Solution**: Use `requirements-local.txt` instead of `requirements.txt`

**Problem**: `ModuleNotFoundError: No module named 'common'`
**Solution**: Ensure virtual environment is activated and using `requirements-local.txt`

**Problem**: `uvicorn` command not found
**Solution**: Activate virtual environment:
```bash
# Linux/Mac
source venv/bin/activate

# Windows (Command Prompt)
venv\Scripts\activate.bat

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
```

**Problem**: Can't run setup scripts on Windows PowerShell
**Solution**: Set execution policy: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` 