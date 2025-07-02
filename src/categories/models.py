from datetime import datetime, timezone
from typing import List, Optional
from sqlmodel import Field, SQLModel, Relationship
from src.ideas.models import Idea
    
from pydantic import BaseModel

class CategoryBase(SQLModel):
    """Base model for categories"""
    name: str = Field(min_length=1, max_length=100)


class Category(CategoryBase, table=True):
    """Model for categories"""
    __tablename__ = "categories"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspaces.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    workspace: "Workspace" = Relationship(back_populates="categories")
    creator: "User" = Relationship()
    idea_categories: List["IdeaCategory"] = Relationship(back_populates="category")


class IdeaCategory(SQLModel, table=True):
    """Many-to-many relationship table between ideas and categories"""
    __tablename__ = "idea_categories"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    idea_id: int = Field(foreign_key="ideas.id", index=True)
    category_id: int = Field(foreign_key="categories.id", index=True)
    
    # Relationships
    idea: "Idea" = Relationship(back_populates="idea_categories")
    category: Category = Relationship(back_populates="idea_categories")
    


class CategoryCreateRequest(BaseModel):
    workspace_id: int
    category_name: str


# Request/Response models
class CategoryCreate(CategoryBase):
    """Schema for creating a new category"""
    workspace_id: int


class CategoryUpdate(SQLModel):
    """Schema for updating a category"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)


class CategoryPublic(CategoryBase):
    """Public schema for categories"""
    id: int
    workspace_id: int
    created_by: int
    created_at: datetime


class CategoryWithDetails(CategoryPublic):
    """Extended category schema with creator details"""
    creator_name: str
    workspace_name: str


class IdeaCategoryCreate(SQLModel):
    """Schema for creating idea-category relationship"""
    idea_id: int
    category_id: int


class IdeaCategoryPublic(SQLModel):
    """Public schema for idea-category relationship"""
    id: int
    idea_id: int
    category_id: int