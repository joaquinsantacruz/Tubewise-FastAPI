from datetime import datetime, timezone
from typing import Optional, List
from sqlmodel import Field, SQLModel, Relationship
from pydantic import field_validator, EmailStr


class UserBase(SQLModel):
    name: str
    email: str = Field(unique=True, index=True)
    profile_picture: Optional[str] = None


class User(UserBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    hashed_password: str
    admin: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=datetime.now(timezone.utc), sa_column_kwargs={"onupdate": datetime.now(timezone.utc)})
    

class UserCreate(UserBase):
    password: str
    
    @field_validator('email')
    def email_must_be_valid(cls, v):
        # Use pydantic's EmailStr for validation
        EmailStr.validate(v)
        return v


class UserPublic(SQLModel):
    name: str
    email: str
    profile_picture: Optional[str] = None


class UserLogin(SQLModel):
    email: str
    password: str


class UserUpdate(SQLModel):
    name: Optional[str] = None
    email: Optional[str] = None
    profile_picture: Optional[str] = None
    admin: Optional[bool] = None