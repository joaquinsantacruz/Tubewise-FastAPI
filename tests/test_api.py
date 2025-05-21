import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

# Ensure the src directory is in the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Application imports
from src.main import app
from src.db import get_session
from src.users.models import User


# In-memory database for tests
@pytest.fixture(name="session")
def session_fixture():
    # Create an in-memory database for testing
    engine = create_engine(
        "sqlite://",  # SQLite in-memory
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session):
    # Dependency override for the DB session in tests
    def get_session_override():
        yield session

    # Override the session dependency
    app.dependency_overrides[get_session] = get_session_override
    
    # Create test client
    client = TestClient(app)
    
    # Yield client and clean up after
    yield client
    app.dependency_overrides.clear()


# Basic test to verify the API responds
def test_api_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "FastAPI working from EC2!"}


# Test for user creation
def test_create_user(client):
    # Test data
    test_user = {
        "name": "Test User",
        "email": "test@example.com",
        "password": "testpassword123"
    }
    
    # Send registration request
    response = client.post("/auth/register", json=test_user)
    
    # Verify response
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == test_user["name"]
    assert data["email"] == test_user["email"]
    # Password should not be returned
    assert "password" not in data
    # Should have an ID
    assert "id" in data
