import os
import jwt
from datetime import datetime, timedelta, timezone
from typing import Annotated
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from passlib.context import CryptContext
# from google.oauth2 import id_token
# from google.auth.transport import requests
import logging
from src.auth.models import TokenData
from src.users.models import User
from src.users.utils import get_user_by_username


load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password):
    return pwd_context.hash(password)


def authenticate_user(username: str, password: str):
    user = get_user_by_username(username)
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, os.getenv("SECRET_KEY"), algorithm=os.getenv("ALGORITHM"))
    return encoded_jwt


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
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
        token_data = TokenData(username=username)
    except InvalidTokenError:
        raise credentials_exception
    user = get_user_by_username(username=token_data.username)
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


# def verify_google_token(token: str):
#     """
#     Verifica un token ID de Google y extrae la información del usuario
    
#     Args:
#         token: El token ID proporcionado por Google
        
#     Returns:
#         dict: La información del usuario verificada desde Google
        
#     Raises:
#         HTTPException: Si hay un error en la verificación del token
#     """
#     try:
#         # ID de cliente de Google desde variables de entorno
#         google_client_id = os.getenv("GOOGLE_CLIENT_ID")
#         if not google_client_id:
#             logger.error("GOOGLE_CLIENT_ID no está configurado en las variables de entorno")
#             raise HTTPException(
#                 status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#                 detail="Google authentication is not properly configured",
#             )
            
#         # Verificar el token con la API de Google
#         idinfo = id_token.verify_oauth2_token(token, requests.Request(), google_client_id)
        
#         # Verificar el issuer
#         if idinfo['iss'] not in ['accounts.google.com', 'https://accounts.google.com']:
#             logger.warning(f"Invalid issuer: {idinfo['iss']}")
#             raise ValueError('Wrong issuer.')
            
#         # Devolver la información del usuario verificada
#         return {
#             'email': idinfo['email'],
#             'name': idinfo.get('name', ''),
#             'picture': idinfo.get('picture', None)
#         }
        
#     except ValueError as e:
#         # Error en la verificación del token
#         logger.error(f"Error verificando token de Google: {str(e)}")
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Invalid Google token",
#         )