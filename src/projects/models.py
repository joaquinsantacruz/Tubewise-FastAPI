from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Column, Integer, ForeignKey
from sqlmodel import Field, Relationship, SQLModel

from src.projects.enums import ProjectStatusEnum

if TYPE_CHECKING:
    from src.ideas.models import Idea
    from src.project_tasks.models import ProjectTask
    from src.project_templates.models import ProjectTemplate
    from src.users.models import User
    from src.workspaceChannels.models import WorkspaceChannel


class ProjectStatus(SQLModel, table=True):
    """Model for project statuses"""
    __tablename__ = "project_statuses"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: ProjectStatusEnum


class Project(SQLModel, table=True):
    """Model for projects"""
    __tablename__ = "projects"
        
    id: Optional[int] = Field(default=None, primary_key=True)
    publish_date: Optional[date] = None
    idea_id: int = Field(
    sa_column=Column(
        Integer,
        ForeignKey("ideas.id", ondelete="CASCADE"),
        nullable=False,
        index=True, 
    )
)
    channel_id: int = Field(foreign_key="workspace_channels.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    status_id: int = Field(foreign_key="project_statuses.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    freelance: Optional[bool] = Field(default=None, nullable=True)
    template_id: Optional[int] = Field(default=None, foreign_key="project_templates.id", index=True)
    
    #Relationships
    idea: "Idea" = Relationship()
    channel: "WorkspaceChannel" = Relationship()
    creator: "User" = Relationship()
    status: ProjectStatus = Relationship()
    template: Optional["ProjectTemplate"] = Relationship()
    tasks: List["ProjectTask"] = Relationship(
        back_populates="project",
        sa_relationship_kwargs={"passive_deletes": True}
    )

    def __init__(self, idea_id: int, channel_id: int, created_by: int, template_id: Optional[int] = None, **kwargs):
        """Initialize project with default values"""
        super().__init__(**kwargs)
        self.idea_id = idea_id
        self.channel_id = channel_id
        self.created_by = created_by
        self.status_id = 1
        self.template_id = template_id
        self.created_at = datetime.now(timezone.utc)
