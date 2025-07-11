from datetime import datetime, timezone
from typing import List, Optional, TYPE_CHECKING
from sqlmodel import Field, SQLModel, Relationship

if TYPE_CHECKING:
    from src.users.models import User
    from src.workspaceChannels.models import WorkspaceChannel
    from src.projects.models import Project
    from src.project_tasks.models import ProjectTask, TemplateTask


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


class TemplateTask(SQLModel, table=True):
    """Model for template tasks"""
    __tablename__ = "template_tasks"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=200)
    template_id: int = Field(foreign_key="project_templates.id", index=True)
    default_collaborator_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    auto_assign: bool = Field(default=False, description="Whether to auto-assign this task to the default collaborator")
    order: int = Field(description="Order of the task in the template")
    
    # Relationships
    template: ProjectTemplate = Relationship(back_populates="template_tasks")
    project_tasks: List["ProjectTask"] = Relationship(back_populates="template_task")


# Request/Response models
class ProjectTemplateCreate(ProjectTemplateBase):
    """Schema for creating a new project template"""
    channel_id: Optional[int] = None


class ProjectTemplateCreateWithTasks(SQLModel):
    """Schema for creating a new project template with its tasks"""
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int] = None
    tasks: List["TemplateTaskCreateItem"] = Field(min_items=1, description="List of tasks to create")


class ProjectTemplateCreateWithTaskNames(SQLModel):
    """Schema for creating a new project template with simple task names (legacy)"""
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int] = None
    task_names: List[str] = Field(min_items=1, description="List of task names in order")


class TemplateTaskCreateItem(SQLModel):
    """Schema for creating individual template tasks"""
    name: str = Field(min_length=1, max_length=200, description="Task name")
    default_collaborator_id: Optional[int] = Field(default=None, description="Default user to assign this task to")
    auto_assign: bool = Field(default=False, description="Whether to auto-assign this task to the default collaborator")
    order: int = Field(ge=1, description="Order position of the task (starting from 1)")


class ProjectTemplateUpdate(SQLModel):
    """Schema for updating a project template (name only)"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)


class TemplateTaskUpdateItem(SQLModel):
    """Schema for updating individual template tasks"""
    id: Optional[int] = Field(default=None, description="Task ID - if provided, will update existing task")
    name: Optional[str] = Field(default=None, min_length=1, max_length=200, description="Task name")
    default_collaborator_id: Optional[int] = Field(default=None, description="Default user to assign this task to")
    auto_assign: Optional[bool] = Field(default=None, description="Whether to auto-assign this task to the default collaborator")
    order: Optional[int] = Field(default=None, ge=1, description="Order position of the task")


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
    tasks: List["TemplateTaskPublic"] = Field(default_factory=list)


class TemplateTaskCreate(SQLModel):
    """Schema for creating a new template task"""
    name: str = Field(min_length=1, max_length=200)
    template_id: int


class TemplateTaskUpdate(SQLModel):
    """Schema for updating a template task"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)


class TemplateTaskPublic(SQLModel):
    """Public schema for template tasks"""
    id: int
    name: str
    template_id: int
    default_collaborator_id: Optional[int]
    auto_assign: bool
    order: int
