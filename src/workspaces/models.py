from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel
from sqlmodel import Field, Relationship, SQLModel

from src.categories.models import Category
from src.workspaceChannels.schemas import (WorkspaceChannelMinimal,
                                          WorkspaceChannelWithUsers)


class WorkspaceBase(SQLModel):
    """Base model for workspaces"""
    name: str = Field(min_length=1, max_length=200)


class Workspace(WorkspaceBase, table=True):
    """Model for workspaces"""
    __tablename__ = "workspaces" 
    
    id: Optional[int] = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Relationships
    owner: "User" = Relationship(back_populates="owned_workspaces")
    channels: List["WorkspaceChannel"] = Relationship(back_populates="workspace")
    categories: List["Category"] = Relationship(back_populates="workspace")


# Request/Response models
class WorkspaceCreate(WorkspaceBase):
    """Schema for creating a new workspace"""
    pass


class WorkspaceUpdate(SQLModel):
    """Schema for updating a workspace"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)


class WorkspacePublic(WorkspaceBase):
    """Public schema for workspaces"""
    id: int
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