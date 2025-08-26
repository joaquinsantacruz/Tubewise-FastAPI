from datetime import datetime, timezone
from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel, Text

from src.ideas.enums import IdeaStateEnum
from src.priorities.models import Priority


class IdeaState(SQLModel, table=True):
    __tablename__ = "idea_states"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: IdeaStateEnum


class Idea(SQLModel, table=True):
    """Model for ideas"""
    __tablename__ = "ideas"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(min_length=1, max_length=200)
    summary: Optional[str] = Field(default=None, sa_column=Text())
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
    idea_categories: List["IdeaCategory"] = Relationship(
        back_populates="idea",
        passive_deletes=True   
    )

    def __init__(self, title: str, summary: str, priority_id: int, channel_id: int, created_by: int, state_id: int = 2):
        """Initialize idea with default values"""
        self.title = title
        self.summary = summary
        self.state_id = state_id
        self.priority_id = priority_id
        self.channel_id = channel_id
        self.created_by = created_by
        self.created_at = datetime.now(timezone.utc)