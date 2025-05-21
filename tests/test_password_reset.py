import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from src.main import app
from src.auth.models import PasswordReset
from src.users.models import User
from src.auth.utils import verify_password
from dotenv import load_dotenv

load_dotenv()

client = TestClient(app)

@pytest.fixture
def test_user(session: Session):
    """Create a test user for password reset tests"""
    from src.auth.utils import hash_password
    
    # Check if test user exists
    user = session.exec(select(User).where(User.email == "test.reset@example.com")).first()
    
    if not user:
        # Create test user
        user = User(
            name="Test Reset User",
            email="test.reset@example.com",
            hashed_password=hash_password("originalpassword")
        )
        session.add(user)
        session.commit()
        session.refresh(user)
    
    return user


def test_forgot_password_with_valid_email(test_user, session: Session):
    """Test forgot password endpoint with a valid email"""
    response = client.post(
        "/auth/forgot-password",
        json={"email": "test.reset@example.com"}
    )
    
    assert response.status_code == 200
    assert "message" in response.json()
    
    # Check that a password reset was created in the database
    password_reset = session.exec(
        select(PasswordReset).where(PasswordReset.email == "test.reset@example.com")
    ).first()
    
    assert password_reset is not None
    assert password_reset.email == "test.reset@example.com"
    assert password_reset.used == False


def test_forgot_password_with_invalid_email(session: Session):
    """Test forgot password endpoint with an invalid email"""
    response = client.post(
        "/auth/forgot-password",
        json={"email": "nonexistent@example.com"}
    )
    
    # Should still return 200 to prevent email enumeration
    assert response.status_code == 200
    assert "message" in response.json()
    
    # Check that no password reset was created
    password_reset = session.exec(
        select(PasswordReset).where(PasswordReset.email == "nonexistent@example.com")
    ).first()
    
    assert password_reset is None


def test_reset_password_flow(test_user, session: Session):
    """Test the complete password reset flow"""
    # Step 1: Request password reset
    forgot_response = client.post(
        "/auth/forgot-password",
        json={"email": test_user.email}
    )
    assert forgot_response.status_code == 200
    
    # Step 2: Get the reset token from the database
    password_reset = session.exec(
        select(PasswordReset).where(
            PasswordReset.email == test_user.email,
            PasswordReset.used == False
        )
    ).first()
    
    assert password_reset is not None
    token = password_reset.token
    
    # Step 3: Reset the password using the token
    reset_response = client.post(
        "/auth/reset-password",
        json={
            "token": token,
            "new_password": "newpassword123"
        }
    )
    assert reset_response.status_code == 200
    
    # Step 4: Verify that the password was updated
    session.refresh(test_user)
    assert verify_password("newpassword123", test_user.hashed_password)
    
    # Step 5: Verify that the token is now marked as used
    session.refresh(password_reset)
    assert password_reset.used == True
    
    # Step 6: Verify that using the token again fails
    reuse_response = client.post(
        "/auth/reset-password",
        json={
            "token": token,
            "new_password": "anotherpassword"
        }
    )
    assert reuse_response.status_code == 400


def test_reset_password_with_invalid_token():
    """Test reset password endpoint with an invalid token"""
    response = client.post(
        "/auth/reset-password",
        json={
            "token": "invalid_token",
            "new_password": "newpassword"
        }
    )
    
    assert response.status_code == 400
