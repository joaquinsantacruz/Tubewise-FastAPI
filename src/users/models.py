from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    
    name: str
    email: str = Field(index=True, unique=True)
    email_verified_at: Optional[datetime] = None
    hashed_password: str
    role: str = Field(default="user")
    remember_token: Optional[str] = None
    profile_picture: Optional[str] = None

    subscription_id: Optional[int] = Field(default=None, foreign_key="subscription.id")
    
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    # (Opcional) relación si querés acceder a la suscripción desde el user
    subscription: Optional["Subscription"] = Relationship(back_populates="users")

    tasks: List["Task"] = Relationship(
        back_populates="users", link_model="UserTaskLink"
    )

    google_credentials: Optional["UserGoogleCredentials"] = Relationship(back_populates="user")


class UserCreate(SQLModel):
    name: str
    email: str
    password: str


class UserLogin(SQLModel):
    email: str
    password: str
