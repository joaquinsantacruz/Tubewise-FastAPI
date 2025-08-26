from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import Column, ForeignKey
from sqlmodel import Field, Relationship, SQLModel

from src.ideas.models import Idea


class Category(SQLModel, table=True):
    """Model for categories"""
    __tablename__ = "categories"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=100)
    workspace_id: int = Field(foreign_key="workspaces.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    workspace: "Workspace" = Relationship(back_populates="categories")
    creator: "User" = Relationship()
    idea_categories: List["IdeaCategory"] = Relationship(back_populates="category")
    

class IdeaCategory(SQLModel, table=True):
    __tablename__ = "idea_categories"

    id: Optional[int] = Field(default=None, primary_key=True)

    idea_id: int = Field(
        sa_column=Column(ForeignKey("ideas.id", ondelete="CASCADE"), index=True)
    )
    category_id: int = Field(foreign_key="categories.id", index=True)

    
    # Relationships
    idea: "Idea" = Relationship(back_populates="idea_categories")
    category: Category = Relationship(back_populates="idea_categories")