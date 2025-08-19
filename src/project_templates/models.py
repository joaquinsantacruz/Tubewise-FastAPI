from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel


if TYPE_CHECKING:
    from src.projects.models import Project
    from src.template_tasks.models import TemplateTask
    from src.users.models import User
    from src.workspaceChannels.models import WorkspaceChannel

class ProjectTemplate(SQLModel, table=True):
    """Model for project templates"""
    __tablename__ = "project_templates"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int] = Field(default=None, foreign_key="workspace_channels.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    channel: Optional["WorkspaceChannel"] = Relationship()
    creator: "User" = Relationship()
    template_tasks: List["TemplateTask"] = Relationship(back_populates="template")
    projects: List["Project"] = Relationship(back_populates="template")