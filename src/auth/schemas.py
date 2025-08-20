from typing import Optional

from fastapi import UploadFile
from pydantic import BaseModel, EmailStr

from src.users.schemas import UserPublic

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class PasswordResetRequest(BaseModel):
    email: EmailStr


class GoogleTokenRequest(BaseModel):
    code: str

class GoogleRedirectResponse(BaseModel):
    url: str


class GoogleRedirectRequest(BaseModel):
    type: str = "login"


class SignupWithProfileRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    profile_picture: Optional[UploadFile] = None


class LogInUserResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserPublic


class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic