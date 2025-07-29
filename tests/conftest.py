"""
Pytest configuration and fixtures for the FastAPI application tests
"""
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
import os

from src.main import app
from src.db import get_session

# Test database configuration
def get_test_engine():
    """Create a test database engine using PostgreSQL"""
    # Use environment variable or fallback to PostgreSQL
    test_db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/test_db")
    engine = create_engine(test_db_url)
    return engine

@pytest.fixture(name="session")
def session_fixture():
    """Create a test database session"""
    engine = get_test_engine()
    
    # Import all models to ensure they're registered
    import src.models
    
    # Drop all tables first, then create them
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session

@pytest.fixture(name="client")
def client_fixture(session: Session):
    """Create a test client with database override"""
    def get_session_override():
        return session
    
    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()

@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    """Setup test environment variables"""
    # Use existing DATABASE_URL from environment or fallback to PostgreSQL
    database_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/test_db")
    
    os.environ.update({
        "DATABASE_URL": database_url,
        "SECRET_KEY": "test_secret_key_for_testing_only",
        "ACCESS_TOKEN_EXPIRE_MINUTES": "30",
        "CORS_ORIGINS": "http://localhost:3000",
        "ALGORITHM": "HS256",
        "GOOGLE_CLIENT_ID": "dummy_client_id",
        "GOOGLE_CLIENT_SECRET": "dummy_client_secret",
        "FRONTEND_URL": "http://localhost:3000",
        "MAIL_USERNAME": "test@example.com",
        "MAIL_PASSWORD": "testpassword",
        "MAIL_FROM": "test@example.com",
        "MAIL_PORT": "587",
        "MAIL_SERVER": "smtp.example.com",
        "MAIL_FROM_NAME": "Test App",
        "MAIL_STARTTLS": "True",
        "MAIL_SSL_TLS": "False",
    })
