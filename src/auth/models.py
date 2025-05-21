from pydantic import BaseModel, EmailStr
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel
from typing import Optional

class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str | None = None


class GoogleTokenRequest(BaseModel):
    token: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class GoogleRedirectResponse(BaseModel):
    url: str


class GoogleRedirectRequest(BaseModel):
    type: str = "login"


class PasswordReset(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True)
    token: str = Field(index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    used: bool = Field(default=False)