from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
import sqlalchemy as sa
from sqlmodel import Field, SQLModel, Relationship
from src.categories.models import IdeaCategories
from src.users.models import User
from src.channels.models import Channel


class IdeaPriority(int, Enum):
    """Enum for idea priority levels"""
    LOW = 0
    MEDIUM = 1
    HIGH = 2


class IdeaBase(SQLModel):
    """Base model for ideas"""
    title: str = Field(min_length=1, max_length=200)
    priority: IdeaPriority = Field(
        default=IdeaPriority.LOW,
        sa_column=sa.Column(sa.Integer, nullable=False)
    )
    project: bool = Field(default=False)


class Idea(IdeaBase, table=True):
    """Model for ideas"""
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Foreign keys
    user_id: int = Field(foreign_key="users.id", index=True)
    channel_id: Optional[int] = Field(default=None, foreign_key="channels.id", index=True)
    
    # Relationships
    user: User = Relationship()
    channel: Channel = Relationship()
    details: Optional["ProjectDetail"] = Relationship(back_populates="idea")
    categories: List["Category"] = Relationship(back_populates="ideas", link_model=IdeaCategories)

    __tablename__ = "ideas"


# Request/Response models
class IdeaCreate(IdeaBase):
    """Schema for creating a new idea"""
    channel_id: Optional[int] = None
    user_id: Optional[int] = None


class IdeaUpdate(SQLModel):
    """Schema for updating an idea"""
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    priority: Optional[IdeaPriority] = None
    project: Optional[bool] = None
    channel_id: Optional[int] = None


class IdeaPublic(IdeaBase):
    """Public schema for ideas"""
    id: int
    created_at: datetime
    updated_at: datetime
    user_id: int
    channel_id: Optional[int]


class IdeaWithDetails(IdeaPublic):
    """Extended idea schema with user and channel details"""
    user_name: str
    channel_name: Optional[str] = None
