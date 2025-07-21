from pydantic import BaseModel, EmailStr
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel
from typing import Optional
from fastapi import UploadFile

from src.users.models import UserPublic

class Token(SQLModel, table=True):
    __tablename__ = "tokens"
    
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    access_token: str = Field(unique=True, index=True)
    refresh_token: Optional[str] = Field(default=None, index=True)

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