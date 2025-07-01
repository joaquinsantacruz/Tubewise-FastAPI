import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, status, Body, BackgroundTasks, UploadFile, File, Form
from sqlmodel import Session, select
from src.db import get_session
from src.users.models import User, UserCreate, UserLogin, UserPublic
from src.auth.models import GoogleTokenRequest, PasswordResetRequest, PasswordReset, Token, SignupWithProfileRequest
from src.auth.utils import (
    create_access_token, hash_password, verify_google_token, verify_password,
    create_password_reset_token, verify_password_reset_token, check_token_expiration
)
from datetime import timedelta, datetime, timezone
import os
import logging
import uuid
from dotenv import load_dotenv
from authlib.integrations.starlette_client import OAuth
from starlette.config import Config
from starlette.responses import JSONResponse
from starlette.requests import Request
from common.mail.mail_service import send_forgot_password_email
from common.s3_utils import upload_file_to_s3
from src.users.utils import get_profile_picture_bucket_config, convert_s3_to_cloudfront_url

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

router = APIRouter()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")


@router.get("/check-session", status_code=status.HTTP_200_OK)
def check_session(
    authorization: str = Header(..., alias="Authorization"),
    session: Session = Depends(get_session)
):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization header")
    
    token = authorization.split(" ")[1]
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        exp = payload.get("exp")

        
        if exp and datetime.now(timezone.utc).timestamp() > exp:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")

        if not email:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
        
     
        user_statement = select(User).where(User.email == email)
        user = session.exec(user_statement).first()

        if user:
            user_data = {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "profile_picture": user.profile_picture,
            }
            return {
                "access_token": token,
                "user": user_data
            }
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    
    return False

@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    profile_picture: UploadFile = File(None),
    session: Session = Depends(get_session)
):
    """
    Endpoint to register a new user with email, password, and optional profile picture.
    Creates a user account, stores hashed password securely, and uploads profile picture if provided.
    
    Args:
        name: User's name
        email: User's email address
        password: User's password
        profile_picture: Optional profile picture file
        session: Database session
        
    Returns:
        UserPublic: The created user data (without password)
        
    Raises:
        HTTPException: 400 status code if email is already registered or file validation fails
    """
    # Check if email already exists
    existing = session.exec(select(User).where(User.email == email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user with hashed password (no profile picture yet)
    hashed_password = hash_password(password)
    db_user = User(
        name=name,
        email=email,
        hashed_password=hashed_password,
        profile_picture=None
    )
    session.add(db_user)
    session.commit()
    session.refresh(db_user)

    # If profile picture is provided, upload it now using the user ID
    if profile_picture:
        allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/gif", "image/webp"]
        if profile_picture.content_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only image files (JPEG, PNG, GIF, WebP) are allowed"
            )
        max_size = 5 * 1024 * 1024  # 5MB
        file_content = await profile_picture.read()
        if len(file_content) > max_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File size must be less than 5MB"
            )
        try:
            bucket_name, cloudfront_domain = get_profile_picture_bucket_config()
            file_extension = profile_picture.filename.split('.')[-1] if '.' in profile_picture.filename else 'jpg'
            env = os.getenv("ENV", "dev")
            unique_filename = f"{env}/{db_user.id}/{uuid.uuid4()}.{file_extension}"
            s3_url = upload_file_to_s3(
                file_content=file_content,
                bucket=bucket_name,
                key=unique_filename,
                content_type=profile_picture.content_type
            )
            if cloudfront_domain:
                profile_picture_url = convert_s3_to_cloudfront_url(unique_filename, cloudfront_domain)
            else:
                profile_picture_url = s3_url
            # Update user with the new profile picture URL
            db_user.profile_picture = profile_picture_url
            session.add(db_user)
            session.commit()
            session.refresh(db_user)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload profile picture: {str(e)}"
            )
    logger.info(f"User registered successfully: {db_user.email}")
    return db_user

@router.post("/register-simple", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register_simple(user: UserCreate, session: Session = Depends(get_session)):
    """
    Simple endpoint to register a new user with email and password only.
    Creates a user account and stores hashed password securely.
    
    Args:
        user: The user registration data (name, email, password)
        session: Database session
        
    Returns:
        UserPublic: The created user data (without password)
        
    Raises:
        HTTPException: 400 status code if email is already registered
    """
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

        logger.info(f"Successful login for user: {user.email}")
        
        access_token_expires = timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30)))
        access_token = create_access_token(
            data={"sub": user.email},
            expires_delta=access_token_expires,
            refresh=False
        )
        
        refresh_token_expires = timedelta(days=30)
        refresh_token = create_access_token(
            data={"sub": user.email},
            expires_delta=refresh_token_expires,
            refresh=True
        )

        if access_token:
            new_token = Token(
                user_id=user.id,
                access_token=access_token
                )
            session.add(new_token)
            session.commit()

        return {
            "access_token": access_token, 
            "refresh_token": refresh_token,
            "token_type": "bearer", 
            "user": user.to_dict()
        }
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
    redirect_uri=config("FRONTEND_URL"),
    jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
    client_kwargs={"scope": "openid profile email"},
)

@router.get("/google/redirect")
async def google_redirect(request: Request, type: str = "login"):
    """
    Endpoint to initiate Google OAuth 2.0 authentication flow.
    Redirects user to Google's consent page and sets up OAuth session.
    
    Args:
        request: FastAPI Request object for session management
        type: Type of authentication ("login" or "link"), defaults to "login"
        
    Returns:
        JSONResponse: Contains the Google OAuth authorization URL
        
    Raises:
        Exception: If OAuth configuration fails
    """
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
    """
    Endpoint to handle Google OAuth callback and authenticate users.
    Verifies Google token, creates new user if needed, or authenticates existing user.
    
    Args:
        code: Google authorization code from OAuth callback
        session: Database session
        
    Returns:
        dict: Contains JWT token, token type, and user information
        
    Raises:
        HTTPException: 500 status code if Google authentication fails
    """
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
            logger.info(f"User created successfully: {user.to_dict()}")
        else:
            logger.info(f"User authenticated with Google: {email}")

        access_token_expires = timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30)))
        access_token = create_access_token(
            data={"sub": email},
            expires_delta=access_token_expires,
            refresh=False
        )
        
        # Generate refresh token
        refresh_token_expires = timedelta(days=7)  # Refresh tokens last longer
        refresh_token = create_access_token(
            data={"sub": email},
            expires_delta=refresh_token_expires,
            refresh=True
        )

        logger.info(f"access_token: {access_token}, \n user {user.to_dict()}")
        return {
            "access_token": access_token, 
            "refresh_token": refresh_token,
            "token_type": "bearer", 
            "user": user.to_dict()
        }

    except HTTPException as e:
        logger.error(f"Google authentication error: {e.detail}")
        raise

    except Exception as e:
        logger.error(f"Unexpected error during Google authentication: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing Google authentication: " + str(e)
        )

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
        # Delete any existing reset tokens for this user
        existing_resets = session.exec(
            select(PasswordReset).where(PasswordReset.email == request.email)
        ).all()
        
        for reset in existing_resets:
            session.delete(reset)
        
        # Store the token in the password_resets table
        password_reset = PasswordReset(
            email=request.email,
            token=token,
            expires_at=expires_at
        )
        
        session.add(password_reset)
        session.commit()
     
        # Send email with reset link
        
        await send_forgot_password_email(
            email=user.email,
            token=token,
            background_tasks=background_tasks
        )
        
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
        if db_token.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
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

@router.post("/verify-token", status_code=status.HTTP_200_OK)
def verify_refresh_token(
    token: str = Body(...),
    session: Session = Depends(get_session)
):
    """
    Endpoint to verify if a refresh token is valid and return new tokens if valid.
    
    Args:
        token: The refresh token to verify
        session: Database session
        
    Returns:
        dict: Contains new access token and refresh token if valid, or error status
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        # Check if token is expired using the utility function
        is_expired = check_token_expiration(token)
        
        if is_expired:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token expired"
            )
        
        # Decode the token to get user information
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        is_refresh = payload.get("refresh", False)
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid token payload"
            )
        
        if not is_refresh:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token is not a refresh token"
            )
        
        # Get user from database
        user = session.exec(select(User).where(User.email == email)).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Generate new access token
        access_token_expires = timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30)))
        new_access_token = create_access_token(
            data={"sub": user.email},
            expires_delta=access_token_expires,
            refresh=False
        )
        
        # Generate new refresh token
        refresh_token_expires = timedelta(days=7)  # Refresh tokens typically last longer
        new_refresh_token = create_access_token(
            data={"sub": user.email},
            expires_delta=refresh_token_expires,
            refresh=True
        )
        
        # Store the new access token in database
        new_token = Token(
            user_id=user.id,
            access_token=new_access_token
        )
        session.add(new_token)
        session.commit()
        
        return {
            "valid": True,
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "user": user.to_dict()
        }
    
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid refresh token"
        )
    except HTTPException:
        # Re-raise HTTPExceptions as they already have the correct format
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Invalid refresh token"
        )