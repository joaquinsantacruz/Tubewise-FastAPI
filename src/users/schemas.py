from pydantic import BaseModel, EmailStr
from sqlmodel import Field, SQLModel
    

class UserCreate(SQLModel):
    name: str
    email: EmailStr = Field(unique=True, index=True)
    password: str


class UserPublic(BaseModel):
    id: int
    name: str
    email: str
    profile_picture: str | None = None

    model_config = {"from_attributes": True}


class UserWithRole(UserPublic):
    role: str
    channel_user_id: int


class UserLogin(SQLModel):
    email: EmailStr
    password: str


class UserUpdate(SQLModel):
    name: str | None = None
    email: str | None = None
    profile_picture: str | None = None