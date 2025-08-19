from datetime import datetime, timezone
from typing import List

from pydantic import BaseModel, EmailStr
from sqlmodel import Field, Relationship, SQLModel


class UserBase(SQLModel):
    name: str
    email: EmailStr = Field(unique=True, index=True)

class User(UserBase, table=True):
    __tablename__ = "users"
    
    id: int | None = Field(default=None, primary_key=True)
    hashed_password: str
    profile_picture: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), 
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Relationships
    owned_workspaces: List["Workspace"] = Relationship(back_populates="owner")
    invites: List["WorkspaceChannelInvite"] = Relationship(back_populates="user_owner")
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "profile_picture": self.profile_picture,
        }
    

class UserCreate(UserBase):
    password: str


class UserPublic(BaseModel):
    id: int
    name: str
    email: str
    profile_picture: str | None = None

    model_config = {"from_attributes": True}


class UserWithRole(UserPublic):
    role: str


class UserLogin(SQLModel):
    email: EmailStr
    password: str


class UserUpdate(SQLModel):
    name: str | None = None
    email: str | None = None
    profile_picture: str | None = None