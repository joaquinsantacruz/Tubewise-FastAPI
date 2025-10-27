from datetime import datetime, timezone
from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel

from src.roles.models import Role


class ChannelUser(SQLModel, table=True):
    """Many-to-many relationship table between channels and users"""
    __tablename__ = "channel_users"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    channel_id: int = Field(foreign_key="workspace_channels.id", index=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    role_id: Optional[int] = Field(foreign_key="roles.id")
    joined_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    channel: "WorkspaceChannel" = Relationship(back_populates="channel_users")
    user: "User" = Relationship()
    role: "Role" = Relationship()


class WorkspaceChannel(SQLModel, table=True):
    """Model for workspace channels"""
    __tablename__ = "workspace_channels"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    channel_name: str = Field(min_length=1, max_length=200)
    youtube_channel_id: Optional[str] = Field(default=None, max_length=100)
    logo: Optional[str] = Field(default=None)
    workspace_id: int = Field(foreign_key="workspaces.id", index=True)
    google_acces_token: Optional[str] = None
    google_refresh_token: Optional[str] = None
    token_expiry: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Relationships
    workspace: "Workspace" = Relationship(back_populates="channels")
    channel_users: List[ChannelUser] = Relationship(back_populates="channel")
    invites: List["WorkspaceChannelInvite"] = Relationship(back_populates="workspace_channel")