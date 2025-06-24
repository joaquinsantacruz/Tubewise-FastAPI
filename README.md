# Tubewise Backend

Repository containing the Backend of Tubewise, built with FastAPI and deployed on EC2.

## Features

- User Authentication (Email/Password)
- Google OAuth Integration
- User Management
- RESTful API Design
- Database Integration with SQLModel and PostgreSQL
- CI/CD with GitHub Actions

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL
- Google API Credentials (for OAuth)

### Installation

#### Option 1: Local Development (Recommended)

For local development, use the local requirements file to avoid Git submodule issues:

1. **Clone the repository** (if not already done)
```bash
git clone https://github.com/Tubewise-OU/tubewise-backend.git
cd tubewise-backend
git submodule update --init --recursive
cd services/main-backend
```

2. **Run the setup script** (recommended):
   - **Linux/Mac**: `./setup-local.sh`
   - **Windows (Command Prompt)**: `setup-local.bat`
   - **Windows (PowerShell)**: `.\setup-local.ps1`

3. **Or manually**:
```bash
python -m venv venv
# Activate virtual environment:
# Linux/Mac: source venv/bin/activate
# Windows (Command Prompt): venv\Scripts\activate.bat
# Windows (PowerShell): .\venv\Scripts\Activate.ps1
pip install -r requirements-local.txt
```

#### Option 2: Standard Installation

For production or CI/CD environments:

```bash
pip install -r requirements.txt
```

**Note**: The standard `requirements.txt` uses Git URLs which may create submodule artifacts in development.

### Environment Setup

1. **Create environment file**
   ```bash
   cp .env.example .env  # if .env.example exists
   # or create .env manually
   ```

2. **Configure environment variables**
   ```bash
   # Required variables
   DATABASE_URL=postgresql://user:password@localhost:5432/tubewise
   SECRET_KEY=your-secret-key-here
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   CORS_ORIGINS=http://localhost:3000
   FRONTEND_URL=http://localhost:3000
   
   # Google OAuth (optional)
   GOOGLE_CLIENT_ID=your-google-client-id
   GOOGLE_CLIENT_SECRET=your-google-client-secret
   
   # Email configuration (optional)
   MAIL_USERNAME=your-email@example.com
   MAIL_PASSWORD=your-email-password
   MAIL_FROM=your-email@example.com
   MAIL_PORT=587
   MAIL_SERVER=smtp.gmail.com
   MAIL_FROM_NAME=Tubewise
   MAIL_STARTTLS=True
   MAIL_SSL_TLS=False
   ```

### Setting up Google OAuth

1. Create a project in the [Google Developer Console](https://console.developers.google.com/)
2. Enable the Google+ API
3. Create OAuth credentials (Web application type)
4. Add your authorized JavaScript origins and redirect URIs
5. Copy your Client ID and Client Secret to the `.env` file

### Running the Application

```bash
# Activate virtual environment (if not already active)
# Linux/Mac: source venv/bin/activate
# Windows (Command Prompt): venv\Scripts\activate.bat
# Windows (PowerShell): .\venv\Scripts\Activate.ps1

# Run the application
uvicorn src.main:app --reload
```

Visit `http://localhost:8000/docs` to see the API documentation.

## Development

### Requirements Files Explained

- **`requirements.txt`**: Used by CI/CD and production deployments. Contains Git URLs for `tubewise-common`.
- **`requirements-local.txt`**: Used for local development. Contains local path references to avoid Git submodule issues.

### Working with the Shared Package

The `tubewise-common` package is located in `../../common/` and contains shared utilities:

- **Local Development**: Changes to `common/` are immediately available when using `requirements-local.txt`
- **Production**: Changes to `common/` must be committed and pushed to trigger CI/CD updates

### Running Tests

```bash
# Run all tests
pytest

# Run tests with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_auth.py

# Run tests with verbose output
pytest -v
```

### Database Migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Code Quality

```bash
# Format code (if black is installed)
black src/

# Lint code (if flake8 is installed)
flake8 src/

# Type checking (if mypy is installed)
mypy src/
```

### CI/CD

This project uses GitHub Actions for continuous integration and deployment. On push to the main branch:
1. Tests are run
2. If tests pass, the application is deployed to EC2

## API Documentation

API documentation is available at `/docs` when the server is running.

## Troubleshooting

### Common Issues

1. **Git Submodule Artifacts**
   - **Problem**: `.gitmodules` file appears in `src/tubewise-common/`
   - **Solution**: Use `requirements-local.txt` instead of `requirements.txt`

2. **Import Errors**
   - **Problem**: `ModuleNotFoundError: No module named 'common'`
   - **Solution**: Ensure you're using `requirements-local.txt` and the virtual environment is activated

3. **Virtual Environment Issues**
   - **Problem**: `uvicorn` command not found
   - **Solution**: Ensure virtual environment is activated:
     ```bash
     # Linux/Mac
     source venv/bin/activate
     
     # Windows (Command Prompt)
     venv\Scripts\activate.bat
     
     # Windows (PowerShell)
     .\venv\Scripts\Activate.ps1
     ```

4. **Database Connection Issues**
   - **Problem**: Can't connect to PostgreSQL
   - **Solution**: Check `DATABASE_URL` in `.env` file and ensure PostgreSQL is running

5. **Port Already in Use**
   - **Problem**: Port 8000 is already occupied
   - **Solution**: Use a different port: `uvicorn src.main:app --reload --port 8001`

6. **Windows PowerShell Execution Policy**
   - **Problem**: Can't run setup scripts
   - **Solution**: Set execution policy: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

## License

This project is licensed under the MIT License - see the LICENSE file for details.
