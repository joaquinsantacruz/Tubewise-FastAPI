from datetime import datetime, timezone
from typing import List

from pydantic import EmailStr
from sqlmodel import Field, Relationship, SQLModel


class User(SQLModel, table=True):
    __tablename__ = "users"
    
    id: int | None = Field(default=None, primary_key=True)
    name: str
    email: EmailStr = Field(unique=True, index=True)
    hashed_password: str
    profile_picture: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), 
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Relationships
    owned_workspaces: List["Workspace"] = Relationship(back_populates="owner")
    invites: List["WorkspaceChannelInvite"] = Relationship(back_populates="user_owner")
    delivery_messages: List["DeliveryMessage"] = Relationship(back_populates="user")
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "profile_picture": self.profile_picture,
        }