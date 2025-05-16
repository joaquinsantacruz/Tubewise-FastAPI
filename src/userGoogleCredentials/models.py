from sqlmodel import SQLModel, Field, Relationship
from typing import Optional
from datetime import datetime


class UserGoogleCredentials(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id")
    
    google_id: Optional[str] = None
    google_token: Optional[str] = None
    google_refresh_token: Optional[str] = None

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    user: Optional["User"] = Relationship(back_populates="google_credentials")

    class Config:
        table_name = "user_google_credentials"
