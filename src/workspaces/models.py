from datetime import datetime, timezone
from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel

from src.categories.models import Category


class Workspace(SQLModel, table=True):
    """Model for workspaces"""
    __tablename__ = "workspaces" 
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=200)
    owner_id: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Relationships
    owner: "User" = Relationship(back_populates="owned_workspaces")
    channels: List["WorkspaceChannel"] = Relationship(back_populates="workspace")
    categories: List["Category"] = Relationship(back_populates="workspace")