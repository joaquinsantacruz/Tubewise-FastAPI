from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel, Text

from src.priorities.models import Priority


class IdeaStateEnum(str, Enum):
    scrapped = "scrapped"
    idea = "idea"
    project = "project"


class IdeaStateBase(SQLModel):
    """Base model for idea states"""
    name: IdeaStateEnum

class IdeaState(IdeaStateBase, table=True):
    __tablename__ = "idea_states"

    id: Optional[int] = Field(default=None, primary_key=True)

class IdeaStateCreate(IdeaStateBase):
    """Schema for creating a new idea state"""
    pass

class IdeaStateUpdate(SQLModel):
    """Schema for updating an idea state"""
    name: Optional[IdeaStateEnum] = None

class IdeaStatePublic(IdeaStateBase):
    """Public schema for idea states"""
    id: int
class IdeaBase(SQLModel):
    """Base model for ideas"""
    title: str = Field(min_length=1, max_length=200)
    summary: Optional[str] = Field(default=None, sa_column=Text())


class Idea(IdeaBase, table=True):
    """Model for ideas"""
    __tablename__ = "ideas"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    state_id: int = Field(foreign_key="idea_states.id", index=True)
    priority_id: int = Field(foreign_key="priorities.id", index=True)
    channel_id: int = Field(foreign_key="workspace_channels.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    state: "IdeaState" = Relationship()
    priority: "Priority" = Relationship()
    channel: "WorkspaceChannel" = Relationship()
    creator: "User" = Relationship()
    idea_categories: List["IdeaCategory"] = Relationship(back_populates="idea")

    def __init__(self, title: str, summary: str,priority_id: int, channel_id: int, created_by: int):
        """Initialize idea with default values"""
        self.title = title
        self.summary = summary
        self.state_id = 2  # Default state is 'idea'
        self.priority_id = priority_id
        self.channel_id = channel_id
        self.created_by = created_by
        self.created_at = datetime.now(timezone.utc)


# Request/Response models
class IdeaCreate(IdeaBase):
    """Schema for creating a new idea"""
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

class IdeaPublic(IdeaBase):
    """Public schema for ideas"""
    id: int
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