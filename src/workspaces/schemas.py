from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel
from sqlmodel import Field, SQLModel

from src.workspaceChannels.schemas import (WorkspaceChannelMinimal,
                                          WorkspaceChannelWithUsers)


class WorkspaceCreate(SQLModel):
    """Schema for creating a new workspace"""
    name: str = Field(min_length=1, max_length=200)


class WorkspaceUpdate(SQLModel):
    """Schema for updating a workspace"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)


class WorkspacePublic(SQLModel):
    """Public schema for workspaces"""
    id: int
    name: str = Field(min_length=1, max_length=200)
    owner_id: int
    created_at: datetime
    updated_at: datetime


class WorkspaceWithDetails(WorkspacePublic):
    """Extended workspace schema with owner details"""
    owner_name: str


class WorkspaceWithChannels(BaseModel):
    """Workspace schema with channels"""
    id: int
    name: str
    owner_id: int
    channels: List[WorkspaceChannelMinimal]

    model_config = {"from_attributes": True}

WorkspaceWithChannels.model_rebuild()

class WorkspaceWithChannelsAndUsers(BaseModel):
    id: int
    name: str
    owner_id: int
    channels: List[WorkspaceChannelWithUsers]

    model_config = {"from_attributes": True}