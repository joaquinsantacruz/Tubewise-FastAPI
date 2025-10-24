from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel
from sqlmodel import Field, SQLModel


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
    role: Optional[str] = None

    model_config = {"from_attributes": True}


class WorkspaceChannelWithUsers(WorkspaceChannelMinimal):
    """Schema to present a workspace channel with its users"""
    users: List[ChannelUserPublic] = []

    model_config = {"from_attributes": True}

class WorkspaceChannelCreate(SQLModel):
    """Schema for creating a workspace channel"""
    channel_name: str = Field(min_length=1, max_length=200)
    youtube_channel_id: Optional[str] = None
    logo: Optional[str] = None
    workspace_id: int


class WorkspaceChannelUpdate(SQLModel):
    """Schema for updating a workspace channel"""
    channel_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    youtube_channel_id: Optional[str] = None
    logo: Optional[str] = None


class WorkspaceChannelPublic(SQLModel):
    """Schema to present public information of a workspace channel"""
    id: int
    channel_name: str = Field(min_length=1, max_length=200)
    youtube_channel_id: Optional[str] = None
    logo: Optional[str] = None
    workspace_id: int
    created_at: datetime
    updated_at: datetime


class WorkspaceChannelWithDetails(WorkspaceChannelPublic):
    """Extended workspace channel schema with workspace details"""
    workspace_name: str
    
    
class YoutubeRedirectResponse(BaseModel):
    """Response model for YouTube redirect"""
    url: str