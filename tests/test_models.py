import os
import sys
import pytest
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

# Ensure that the src directory is in the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.users.models import User
from src.auth.utils import hash_password


@pytest.fixture(name="session")
def session_fixture():
    # Create an in-memory database for testing
    engine = create_engine(
        "sqlite://",  # SQLite in memory
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


def test_user_model(session):
    """Test to verify that the User model works correctly"""
    # Create a test user
    test_user = User(
        name="Test User",
        email="test@example.com",
        hashed_password=hash_password("testpassword123")
    )
    
    # Add to the session and commit
    session.add(test_user)
    session.commit()
    
    # Refresh to get id and other generated fields
    session.refresh(test_user)
    
    # Assertions
    assert test_user.id is not None
    assert test_user.name == "Test User"
    assert test_user.email == "test@example.com"
    
    # Check that created_at and updated_at are set
    assert test_user.created_at is not None
    assert test_user.updated_at is not None
    
    # Check that to_dict() works
    user_dict = test_user.to_dict()
    assert user_dict["id"] == test_user.id
    assert user_dict["name"] == test_user.name
    assert user_dict["email"] == test_user.email
    assert "hashed_password" not in user_dict  # Should not be in to_dict
