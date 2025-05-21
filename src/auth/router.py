from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from src.db import get_session
from src.users.models import User, UserCreate, UserLogin, UserPublic
from src.auth.models import GoogleTokenRequest
from src.auth.utils import create_access_token, hash_password, verify_password, verify_google_token
from datetime import timedelta
import os
import logging
from dotenv import load_dotenv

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


@router.post("/login/google", response_model=dict)
def login_with_google(token_request: GoogleTokenRequest, session: Session = Depends(get_session)):
    try:
        user_info = verify_google_token(token_request.token)
        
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
            detail="Error processing Google authentication"
        )