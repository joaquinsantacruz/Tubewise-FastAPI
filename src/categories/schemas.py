from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from sqlmodel import Field, SQLModel


class CategoryCreate(SQLModel):
    """Schema for creating a new category"""
    name: str = Field(min_length=1, max_length=100)
    workspace_id: int


class CategoryUpdate(SQLModel):
    """Schema for updating a category"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)


class CategoryPublic(SQLModel):
    """Public schema for categories"""
    id: int
    name: str
    workspace_id: int
    created_by: int
    created_at: datetime


class CategoryWithDetails(CategoryPublic):
    """Extended category schema with creator details"""
    creator_name: str
    workspace_name: str


class CategoryCreateRequest(BaseModel):
    workspace_id: int
    category_name: str


class IdeaCategoryCreate(SQLModel):
    """Schema for creating idea-category relationship"""
    idea_id: int
    category_id: int


class IdeaCategoryPublic(SQLModel):
    """Public schema for idea-category relationship"""
    id: int
    idea_id: int
    category_id: int