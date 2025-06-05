from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, SQLModel, Relationship, Text
from src.priorities.models import Priority


class IdeaBase(SQLModel):
    """Base model for ideas"""
    title: str = Field(min_length=1, max_length=200)
    summary: Optional[str] = Field(default=None, sa_column=Text())


class Idea(IdeaBase, table=True):
    """Model for ideas"""
    __tablename__ = "ideas"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    priority_id: int = Field(foreign_key="priorities.id", index=True)
    channel_id: int = Field(foreign_key="workspace_channels.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    priority: "Priority" = Relationship()
    channel: "WorkspaceChannel" = Relationship()
    creator: "User" = Relationship()
    idea_categories: list["IdeaCategory"] = Relationship(back_populates="idea")


# Request/Response models
class IdeaCreate(IdeaBase):
    """Schema for creating a new idea"""
    priority_id: int
    channel_id: int


class IdeaUpdate(SQLModel):
    """Schema for updating an idea"""
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    summary: Optional[str] = None
    priority_id: Optional[int] = None
    channel_id: Optional[int] = None


class IdeaPublic(IdeaBase):
    """Public schema for ideas"""
    id: int
    priority_id: int
    channel_id: int
    created_by: int
    created_at: datetime


class IdeaWithDetails(IdeaPublic):
    """Extended idea schema with related details"""
    priority_name: str
    channel_name: str
    creator_name: str


class ProjectConversionRequest(SQLModel):
    """Schema for converting an idea to a project"""
    channel_id: int
    publish_date: Optional[str] = None