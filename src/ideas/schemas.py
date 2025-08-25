from datetime import datetime
from typing import List, Optional

from sqlmodel import Field, SQLModel, Text

from src.ideas.enums import IdeaStateEnum


class IdeaStateCreate(SQLModel):
    """Schema for creating a new idea state"""
    name: IdeaStateEnum


class IdeaStateUpdate(SQLModel):
    """Schema for updating an idea state"""
    name: Optional[IdeaStateEnum] = None


class IdeaStatePublic(SQLModel):
    """Public schema for idea states"""
    id: int
    name: IdeaStateEnum


class IdeaCreate(SQLModel):
    """Schema for creating a new idea"""
    title: str = Field(min_length=1, max_length=200)
    summary: Optional[str] = Field(default=None, sa_column=Text())
    priority_id: int
    channel_id: int
    categories: List[str] = []


class IdeaUpdate(SQLModel):
    """Schema for updating an idea"""
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    summary: Optional[str] = None
    state_id: Optional[int] = None
    priority_id: Optional[int] = None
    channel_id: Optional[int] = None
    categories: Optional[List[str]] = None 

class IdeaPublic(SQLModel):
    """Public schema for ideas"""
    id: int
    title: str
    summary: Optional[str]
    state_id: int
    priority_id: int
    channel_id: int
    created_by: int
    created_at: datetime
    categories: List[str] = []


class IdeaWithDetails(IdeaPublic):
    """Extended idea schema with related details"""
    state_name: str
    priority_name: str
    channel_name: str
    creator_name: str


class ProjectConversionRequest(SQLModel):
    """Schema for converting an idea to a project"""
    channel_id: int
    publish_date: Optional[str] = None