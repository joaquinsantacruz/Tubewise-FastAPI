import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from google.auth.transport import requests
from google.oauth2 import id_token
from google_auth_oauthlib.flow import Flow
from jwt.exceptions import InvalidTokenError
from passlib.context import CryptContext
from sqlmodel import Session

from src.auth.models import Token
from src.db import get_session
from src.users.utils import get_user_by_username
from sqlmodel import Session, select

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password):
    return pwd_context.hash(password)


def authenticate_user(username: str, password: str, session: Session = Depends(get_session)):
    user = get_user_by_username(username=username, session=session)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user


def create_access_token(data: dict, expires_delta: timedelta = None, refresh: bool = False):   
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + expires_delta if expires_delta else timedelta(minutes=30)
    to_encode.update({"exp": expire})
    to_encode.update({"refresh": refresh})

    encoded_jwt = jwt.encode(
        payload=to_encode,
        key=os.getenv("SECRET_KEY"),
        algorithm=os.getenv("ALGORITHM")
    )

    return encoded_jwt


def check_token_expiration(token: str):
    """
    Checks if the provided JWT token is expired.
    
    Args:
        token: The JWT token to check
        
    Returns:
        bool: True if the token is expired, False otherwise
    """
    try:
        payload = jwt.decode(
            token, os.getenv("SECRET_KEY"),
            algorithms=[os.getenv("ALGORITHM")]
        )
        exp = payload.get("exp")
        if exp is None:
            return True
        return datetime.fromtimestamp(exp, timezone.utc) < datetime.now(timezone.utc)
    except InvalidTokenError:
        return True


async def get_current_user(
        token: Annotated[str, Depends(oauth2_scheme)],
        session: Session = Depends(get_session)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, os.getenv("SECRET_KEY"), algorithms=[os.getenv("ALGORITHM")])
        username = payload.get("sub")
        if username is None:
            raise credentials_exception
    except Exception as e:
        print("JWT decode failed:", str(e))
        raise credentials_exception
    user = get_user_by_username(username=username, session=session)
    if user is None:
        raise credentials_exception
    return user


def create_password_reset_token(email: str):
    """
    Creates a JWT token for password reset.
    
    Args:
        email: User email for password reset
        
    Returns:
        tuple: (token, expires_at) The JWT token and expiry time
    """
    expires_delta = timedelta(hours=24)
    expire = datetime.now(timezone.utc) + expires_delta
    
    to_encode = {
        "sub": email,
        "exp": expire,
        "type": "password_reset"
    }
    
    encoded_jwt = jwt.encode(to_encode, os.getenv("SECRET_KEY"), algorithm=os.getenv("ALGORITHM"))
    
    logger.info(f"Password reset token created for: {email}")
    return encoded_jwt, expire


def verify_password_reset_token(token: str):
    """
    Verifies a password reset token.
    
    Args:
        token: The password reset token to verify
        
    Returns:
        str: The email address associated with the token
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(token, os.getenv("SECRET_KEY"), algorithms=[os.getenv("ALGORITHM")])
        email = payload.get("sub")
        token_type = payload.get("type")
        
        if email is None or token_type != "password_reset":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid token"
            )
            
        return email
        
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token validation failed"
        )


def create_google_auth_url(redirect_type: str = "login") -> str:
    """
    Generates a URL for authentication with Google OAuth2.
    
    Args:
        redirect_type: Type of redirection ('login' or 'link')
        
    Returns:
        str: URL for authentication with Google
    """
    # Configure the redirect URI according to the type
    front_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
    
    if redirect_type == "link":
        redirect_uri = f"{front_url}/link/google/callback"
    else:  # default to login
        redirect_uri = f"{front_url}/auth/callback/google"
    
    # Create the OAuth2 flow for Google
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        logger.error("GOOGLE_CLIENT_ID or GOOGLE_CLIENT_SECRET not configured")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Google authentication is not properly configured"
        )
    
    # Create an OAuth flow from client secrets
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [redirect_uri]
            }
        },
        scopes=["openid", "email", "profile", "https://www.googleapis.com/auth/youtube.readonly"]
    )

    # Set the redirect URL
    flow.redirect_uri = redirect_uri
    
    # Generate the authorization URL
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
    )
    
    logger.info(f"Google authorization URL generated for type: {redirect_type}")
    
    return authorization_url

def log_access_token(
    token: str,
    user_id: int,
    session: Session
):
    """
    Logs the access token for a user session.

    Args:
        token: The access token to log
        user_id: The ID of the user associated with the token
        session: Database session

    Returns:
        Token: The logged token object
    """
    # Search for existing token by user_id
    existing_token = session.exec(select(Token).where(Token.user_id == user_id)).first()
    
    if existing_token:
        # Update existing access_token
        existing_token.access_token = token
        session.commit()
        session.refresh(existing_token)
        return existing_token
    else:
        # Create new token if it doesn't exist
        new_token = Token(
            access_token=token,
            user_id=user_id
        )
        session.add(new_token)
        session.commit()
        session.refresh(new_token)
        return new_token


def log_refresh_token(
    token: str,
    user_id: int,
    session: Session
):
    """
    Logs the refresh token for a user session.
    
    Args:
        token: The refresh token to log
        user_id: The ID of the user associated with the token
        session: Database session
        
    Returns:
        Token: The logged token object
    """
    # Search for existing token by user_id
    existing_token = session.exec(select(Token).where(Token.user_id == user_id)).first()
    
    if existing_token:
        # Update existing refresh_token
        existing_token.refresh_token = token
        session.commit()
        session.refresh(existing_token)
        return existing_token
    else:
        # Create new token if it doesn't exist
        new_token = Token(
            refresh_token=token,
            user_id=user_id
        )
        session.add(new_token)
        session.commit()
        session.refresh(new_token)
        return new_token


def verify_google_token(auth_code: str):
    """
    Exchanges a Google authorization code for tokens and verifies the ID token
    
    Args:
        auth_code: The authorization code provided by Google
        
    Returns:
        dict: The verified user information from Google
        
    Raises:
        HTTPException: If there is an error exchanging or verifying the token
    """
    try:
        # Google client info from environment variables
        client_id = os.getenv("GOOGLE_CLIENT_ID")
        client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
        redirect_uri = f"{os.getenv('FRONTEND_URL')}/auth/callback/google"
        
        if not client_id or not client_secret:
            logger.error("GOOGLE_CLIENT_ID or GOOGLE_CLIENT_SECRET not configured")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
                detail="Google authentication not properly configured"
            )
            
        # Create a flow instance to exchange an authorization code for credentials
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [redirect_uri]
                }
            },
            scopes = [
                "openid",
                "https://www.googleapis.com/auth/userinfo.profile",
                "https://www.googleapis.com/auth/userinfo.email"
            ]
        )
        
        flow.redirect_uri = redirect_uri
        
        # Exchange auth code for tokens
        flow.fetch_token(code=auth_code)
        
        # Get the ID token from the credentials
        credentials = flow.credentials
        id_token_str = credentials.id_token
        
        # Verify the ID token
        idinfo = id_token.verify_oauth2_token(
            id_token_str, 
            requests.Request(), 
            client_id
        )
        
        # Verify the issuer
        if idinfo['iss'] not in ['accounts.google.com', 'https://accounts.google.com']:
            logger.warning(f"Invalid issuer: {idinfo['iss']}")
            raise ValueError('Wrong issuer.')
            
        # Return user information
        return {
            'email': idinfo['email'],
            'name': idinfo.get('name', ''),
            'picture': idinfo.get('picture', None)
        }
    
    except ValueError as e:
        logger.error(f"Error verifying Google token: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid Google token: {str(e)}",
        )
    except Exception as e:
        logger.error(f"Unexpected error during Google token verification: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error exchanging or verifying token: {str(e)}",
        )

def get_token_by_refresh_token(
    refresh_token: str,
    session: Session
):
    """
    Retrieves a refresh token from the database.
    
    Args:
        refresh_token: The refresh token to search for
        session: Database session
        
    Returns:
        Token: The token object if found, None otherwise
    """
    return session.exec(
        select(Token).where(Token.refresh_token == refresh_token)
    ).first()

def get_token_by_user_id(
    user_id: int,
    session: Session
):
    """
    Retrieves a refresh token by user ID.
    
    Args:
        user_id: The ID of the user to search for
        session: Database session
        
    Returns:
        Token: The token object if found, None otherwise
    """
    return session.exec(
        select(Token).where(Token.user_id == user_id)
    ).first()