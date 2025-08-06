from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel

from src.template_tasks.models import (TemplateTaskCreateItem,
                                       TemplateTaskPublic)

if TYPE_CHECKING:
    from src.projects.models import Project
    from src.template_tasks.models import TemplateTask
    from src.users.models import User
    from src.workspaceChannels.models import WorkspaceChannel


class ProjectTemplateBase(SQLModel):
    """Base model for project templates"""
    name: str = Field(min_length=1, max_length=200)

class ProjectTemplate(ProjectTemplateBase, table=True):
    """Model for project templates"""
    __tablename__ = "project_templates"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    channel_id: Optional[int] = Field(default=None, foreign_key="workspace_channels.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    channel: Optional["WorkspaceChannel"] = Relationship()
    creator: "User" = Relationship()
    template_tasks: List["TemplateTask"] = Relationship(back_populates="template")
    projects: List["Project"] = Relationship(back_populates="template")


# Request/Response models
class ProjectTemplateCreate(ProjectTemplateBase):
    """Schema for creating a new project template"""
    channel_id: Optional[int] = None


class ProjectTemplateCreateWithTasks(SQLModel):
    """Schema for creating a new project template with its tasks"""
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int] = None
    tasks: List[TemplateTaskCreateItem] = Field(min_items=1, description="List of tasks to create")


class ProjectTemplateCreateWithTaskNames(SQLModel):
    """Schema for creating a new project template with simple task names (legacy)"""
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int] = None
    task_names: List[str] = Field(min_items=1, description="List of task names in order")


class ProjectTemplateUpdate(SQLModel):
    """Schema for updating a project template (name only)"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)


class ProjectTemplatePublic(ProjectTemplateBase):
    """Public schema for project templates"""
    id: int
    channel_id: Optional[int]
    created_by: int
    created_at: datetime


class ProjectTemplateListItem(SQLModel):
    """Schema for project template list items (only name and id)"""
    id: int
    name: str


class ProjectTemplateWithDetails(ProjectTemplatePublic):
    """Extended project template schema with related details"""
    channel_name: Optional[str]
    creator_name: str
    task_count: int


class ProjectTemplateWithTasks(ProjectTemplatePublic):
    """Project template schema with tasks"""
    tasks: List[TemplateTaskPublic] = Field(default_factory=list)
