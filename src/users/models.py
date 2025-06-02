from datetime import datetime, timezone
from typing import List
from sqlmodel import Field, Relationship, SQLModel
from pydantic import EmailStr


class UserBase(SQLModel):
    name: str
    email: EmailStr = Field(unique=True, index=True)

class User(UserBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    hashed_password: str
    profile_picture: str | None = None
    admin: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), 
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    channels_link: List["ChannelUser"] = Relationship(back_populates="user")

    __tablename__ = "users"

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "profile_picture": self.profile_picture,
        }
    

class UserCreate(UserBase):
    password: str


class UserPublic(SQLModel):
    id: int
    name: str
    email: str
    profile_picture: str | None = None


class UserLogin(SQLModel):
    email: EmailStr
    password: str


class UserUpdate(SQLModel):
    name: str | None = None
    email: str | None = None
    profile_picture: str | None = None
    admin: str | None = None 