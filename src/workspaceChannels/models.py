from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel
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


class WorkspaceChannelBase(SQLModel):
    """Base model for workspace channels"""
    channel_name: str = Field(min_length=1, max_length=200)
    youtube_channel_id: Optional[str] = None
    logo: Optional[str] = None


class WorkspaceChannel(WorkspaceChannelBase, table=True):
    """Model for workspace channels"""
    __tablename__ = "workspace_channels"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspaces.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Relationships
    workspace: "Workspace" = Relationship(back_populates="channels")
    channel_users: List[ChannelUser] = Relationship(back_populates="channel")
    invites: List["WorkspaceChannelInvite"] = Relationship(back_populates="workspace_channel")


# Request/Response models
class ChannelUserCreate(SQLModel):
    """Schema to add a user to a channel"""
    channel_id: int
    user_id: int
    role_id: int


class ChannelUserUpdate(SQLModel):
    """Schema for updating a channel user"""
    role_id: Optional[int] = None


class ChannelUserPublic(SQLModel):
    """Schema to present public information of a user in a channel"""
    id: int
    channel_id: int
    user_id: int
    role_id: int
    joined_at: datetime
    
    
class WorkspaceChannelMinimal(BaseModel):
    id: int
    channel_name: str
    logo: Optional[str] = None

    model_config = {"from_attributes": True}


class WorkspaceChannelWithUsers(WorkspaceChannelMinimal):
    """Schema to present a workspace channel with its users"""
    users: List[ChannelUserPublic] = []

    model_config = {"from_attributes": True}

class WorkspaceChannelCreate(WorkspaceChannelBase):
    """Schema for creating a workspace channel"""
    workspace_id: int


class WorkspaceChannelUpdate(SQLModel):
    """Schema for updating a workspace channel"""
    channel_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    youtube_channel_id: Optional[str] = None
    logo: Optional[str] = None


class WorkspaceChannelPublic(WorkspaceChannelBase):
    """Schema to present public information of a workspace channel"""
    id: int
    workspace_id: int
    created_at: datetime
    updated_at: datetime


class WorkspaceChannelWithDetails(WorkspaceChannelPublic):
    """Extended workspace channel schema with workspace details"""
    workspace_name: str
    
    
class YoutubeRedirectResponse(BaseModel):
    """Response model for YouTube redirect"""
    url: str