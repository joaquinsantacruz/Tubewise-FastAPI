import pprint
import re
from fastapi import APIRouter, Depends, HTTPException, status, Body, BackgroundTasks
from sqlmodel import Session, select
from src.db import get_session
from src.users.models import User, UserCreate, UserLogin, UserPublic
from src.auth.models import GoogleTokenRequest, PasswordResetRequest, PasswordReset, Token
from src.auth.utils import (
    create_access_token, hash_password, verify_google_token, verify_password,
    create_password_reset_token, verify_password_reset_token, send_password_reset_email,
    log_token
)
from datetime import timedelta, datetime, timezone
import os
import logging
from dotenv import load_dotenv
from authlib.integrations.starlette_client import OAuth
from starlette.config import Config
from starlette.responses import JSONResponse
from starlette.requests import Request
from src.users.utils import get_user_by_email_or_create
from src.mail.utils import send_forgot_password_email

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

router = APIRouter()

@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == user.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = hash_password(user.password)
    db_user = User(
        name=user.name,
        email=user.email,
        hashed_password=hashed_password,
    )
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user

@router.post("/login", response_model=dict)
def login(form_data: UserLogin, session: Session = Depends(get_session)):
    """
    Endpoint to authenticate users with email and password.
    Returns a JWT token if credentials are valid.
    
    Args:
        form_data: The login credentials (email and password)
        session: Database session
    
    Returns:
        dict: Contains the JWT token and user info
        
    Raises:
        HTTPException: 400 status code if credentials are invalid
    """
    try:
        user = session.exec(select(User).where(User.email == form_data.email)).first()
        if not user or not verify_password(form_data.password, user.hashed_password):
            logger.info(f"Failed login attempt for email: {form_data.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect email or password.",
            )

        # Log successful login
        logger.info(f"Successful login for user: {user.email}")
        
        access_token_expires = timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30)))
        access_token = create_access_token(
            data={"sub": user.email},
            expires_delta=access_token_expires
        )
        return {"access_token": access_token, "token_type": "bearer", "user": user.to_dict()}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during login: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password.",
        )
    

@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(token: str, session: Session = Depends(get_session)):
    """
    Endpoint to log out a user by invalidating the JWT token.
    
    Args:
        token: The JWT token to invalidate
        session: Database session
        
    Returns:
        dict: A success message
        
    Raises:
        HTTPException: If something goes wrong
    """
    try:
        db_token = session.exec(select(Token).where(Token.access_token == token)).first()
        if db_token:
            session.delete(db_token)
            session.commit()
        
        logger.info(f"User logged out successfully.")
        return {"message": "Logged out successfully."}
    except Exception as e:
        logger.error(f"Error during logout: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing request"
        )

config = Config('.env')
oauth = OAuth()

oauth.register(
    name="google_login",
    client_id=config("GOOGLE_CLIENT_ID"),
    client_secret=config("GOOGLE_CLIENT_SECRET"),
    authorize_url="https://accounts.google.com/o/oauth2/auth",
    authorize_params=None,
    access_token_url="https://accounts.google.com/o/oauth2/token",
    access_token_params=None,
    refresh_token_url=None,
    authorize_state=config("SECRET_KEY"),
    redirect_uri=config("FRONTEND_URL"), # A chequear, tiene que ser como en google console
    jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
    client_kwargs={"scope": "openid profile email"},
)

@router.get("/google/redirect")
async def google_redirect(request: Request, type: str = "login"):
    redirect_url = {
        "login": f"{os.getenv('FRONTEND_URL')}/auth/callback/google",
        "link": f"{os.getenv('FRONTEND_URL')}/link/google/callback"
    }.get(type, f"{os.getenv('FRONTEND_URL')}/auth/callback/google")
    request.session["login_redirect"] = os.getenv("FRONTEND_URL")

    # Add YouTube scopes to access channel information
    scopes = [
        "openid",
        "https://www.googleapis.com/auth/userinfo.profile",
        "https://www.googleapis.com/auth/userinfo.email"
    ]
    
    # Pass additional scopes to get YouTube channel data
    redirect_url = await oauth.google_login.authorize_redirect(
        request, 
        redirect_url, 
        prompt="consent",
        scope=" ".join(scopes)
    )
    
    return JSONResponse({
        "url": redirect_url.headers["Location"]
    })


@router.post("/callback/google")
def login_with_google(code: GoogleTokenRequest, session: Session = Depends(get_session)):
    try:
        user_info = verify_google_token(code.code)

        email = user_info['email']
        user = session.exec(select(User).where(User.email == email)).first()

        if not user:
            logger.info(f"Creating new user from Google: {email}")
            import secrets
            random_password = secrets.token_hex(16)
            hashed_password = hash_password(random_password)

            user = User(
                name=user_info['name'],
                email=email,
                hashed_password=hashed_password,
                profile_picture=user_info['picture']
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            logger.info(f"User created successfully: {user.id}")
        else:
            logger.info(f"User authenticated with Google: {email}")

        access_token_expires = timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30)))
        access_token = create_access_token(
            data={"sub": user.email},
            expires_delta=access_token_expires
        )

        return {"access_token": access_token, "token_type": "bearer", "user": user.to_dict()}

    except HTTPException as e:
        logger.error(f"Google authentication error: {e.detail}")
        raise

    except Exception as e:
        logger.error(f"Unexpected error during Google authentication: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing Google authentication: " + str(e)
        )

# @router.post("/callback/google")
# async def login_with_google(request: Request):
#     try:
#         token = await oauth.google_login.authorize_access_token(request)
#     except Exception as e:
#         logger.error(f"Google authentication error: {str(e)}")
#         raise HTTPException(status_code=401, detail=f"Google authentication failed: {str(e)}")

#     try:
#         user_info_endpoint = "https://www.googleapis.com/oauth2/v2/userinfo"
#         headers = {"Authorization": f'Bearer {token["access_token"]}'}
#         google_response = request.get(user_info_endpoint, headers=headers)
#         user_info = google_response.json()
#     except Exception as e:
#         raise HTTPException(status_code=401, detail=f"Google authentication failed: {str(e)}")

#     user = token.get("userinfo")
#     expires_in = token.get("expires_in")
#     user_id = user.get("sub")
#     iss = user.get("iss")

#     user_email = user.get("email")
#     user_name = user_info.get("name")
#     user_pic = user_info.get("picture")

#     if iss not in ["https://accounts.google.com", "accounts.google.com"]:
#         raise HTTPException(status_code=401, detail=f"Google authentication failed: {str(e)}")

#     if user_id is None:
#         raise HTTPException(status_code=401, detail=f"Google authentication failed: {str(e)}")

#     # Create JWT token
#     access_token_expires = timedelta(seconds=expires_in)
#     access_token = create_access_token(data={"sub": user_id, "email": user_email}, expires_delta=access_token_expires)

#     user = get_user_by_email_or_create(user_email, user_name, user_pic)
#     token = log_token(access_token, user.id)

#     return JSONResponse({
#         "user": user,
#         "token": token
#     })


from pydantic import BaseModel, EmailStr

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

@router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password( background_tasks: BackgroundTasks, request: PasswordResetRequest, session: Session = Depends(get_session)):
    """
    Endpoint to handle password reset requests by sending email with secure token.
    
    Args:
        request: Contains the user's email
        session: Database session
        
    Returns:
        dict: A success message
        
    Raises:
        HTTPException: If something goes wrong
    """
    try:
        # Check if email exists in the database
        user = session.exec(select(User).where(User.email == request.email)).first()
        if not user:
            logger.warning(f"Password reset attempted for non-existent email: {request.email}")
            # We return a 200 response even if the email doesn't exist for security reasons
            # This prevents email enumeration attacks
            return {"message": "If your email is registered, you will receive a password reset link"}

        # Generate a JWT token for password reset
        token, expires_at = create_password_reset_token(request.email)

        # Store the token in the password_resets table
        password_reset = PasswordReset(
            email=request.email,
            token=token,
            expires_at=expires_at
        )

        await send_forgot_password_email(
        email=user.email,
        token=token,
        background_tasks=background_tasks
    )
        
        # Delete any existing reset tokens for this user
        existing_resets = session.exec(
            select(PasswordReset).where(PasswordReset.email == request.email)
        ).all()
        
        for reset in existing_resets:
            session.delete(reset)
        
        session.add(password_reset)
        session.commit()
        
        # Send email with reset link
        send_password_reset_email(request.email, token)
        
        logger.info(f"Password reset requested for: {request.email}")
        return {"message": "If your email is registered, you will receive a password reset link"}
    
    except Exception as e:
        logger.error(f"Error processing password reset request: {str(e)}")
        # Return a generic error message to avoid leaking information
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing request"
        )


@router.post("/reset-password", status_code=status.HTTP_200_OK)
def reset_password(
    token: str = Body(...),
    new_password: str = Body(...),
    session: Session = Depends(get_session)
):
    """
    Endpoint to reset password using a token.
    
    Args:
        token: The reset token from the email
        new_password: The new password to set
        session: Database session
        
    Returns:
        dict: A success message
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        # Verify the token and get the email
        email = verify_password_reset_token(token)
        
        # Check if the token exists in the database and hasn't been used
        db_token = session.exec(
            select(PasswordReset).where(
                PasswordReset.token == token,
                PasswordReset.email == email,
                PasswordReset.used == False
            )
        ).first()
        
        if not db_token:
            logger.warning(f"Invalid or used password reset token: {token[:10]}...")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired token"
            )
            
        # Check if token is expired
        if db_token.expires_at < datetime.now(timezone.utc):
            logger.warning(f"Expired password reset token: {token[:10]}...")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token expired"
            )
        
        # Get the user and update password
        user = session.exec(select(User).where(User.email == email)).first()
        if not user:
            logger.error(f"User not found for valid token: {email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User not found"
            )
            
        # Hash and set the new password
        hashed_password = hash_password(new_password)
        user.hashed_password = hashed_password
        
        # Mark token as used
        db_token.used = True
        
        # Save changes
        session.add(user)
        session.add(db_token)
        session.commit()
        
        logger.info(f"Password reset successful for: {email}")
        return {"message": "Password has been reset successfully"}
        
    except HTTPException:
        # Re-raise HTTPExceptions as they already have the correct format
        raise
        
    except Exception as e:
        logger.error(f"Error processing password reset: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing request"
        )