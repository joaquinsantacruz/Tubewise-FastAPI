from datetime import datetime, timezone, date
from enum import Enum
from typing import List, Optional, TYPE_CHECKING
from pydantic import BaseModel
from sqlmodel import Field, SQLModel, Relationship
from src.users.models import User, UserPublic

if TYPE_CHECKING:
    from src.projects.models import Project
    from src.template_tasks.models import TemplateTask
    from src.priorities.models import Priority

class TaskStatusEnum(str, Enum):
    """Enum for task status"""
    not_started = "not_started"
    in_progress = "in_progress"
    submitted = "submitted"
    approved = "approved"
    modification_requested = "modification_requested"
    completed = "completed"


class TaskStatusBase(SQLModel):
    """Base model for task statuses"""
    name: TaskStatusEnum


class TaskStatus(TaskStatusBase, table=True):
    """Model for task statuses"""
    __tablename__ = "task_statuses"
    
    id: Optional[int] = Field(default=None, primary_key=True)


class ProjectTask(SQLModel, table=True):
    """Model for project tasks"""
    __tablename__ = "project_tasks"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    template_task_id: Optional[int] = Field(default=None, foreign_key="template_tasks.id", index=True)
    is_from_template: bool = Field(default=False)
    name: str = Field(min_length=1, max_length=200)
    instruction: Optional[str] = Field(default=None)
    assignee_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    deadline: Optional[date] = None
    priority_id: int = Field(foreign_key="priorities.id", index=True)
    status_id: int = Field(foreign_key="task_statuses.id", index=True)
    created_by: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project: "Project" = Relationship()
    template_task: Optional["TemplateTask"] = Relationship(back_populates="project_tasks")
    assignee: Optional["User"] = Relationship(sa_relationship_kwargs={"foreign_keys": "[ProjectTask.assignee_id]"})
    creator: Optional["User"] = Relationship(sa_relationship_kwargs={"foreign_keys": "[ProjectTask.created_by]"})
    priority: "Priority" = Relationship()
    status: TaskStatus = Relationship()
    attachments: List["ProjectTaskAttachment"] = Relationship(back_populates="task")
    external_links: List["ProjectTaskExternalLink"] = Relationship(back_populates="task")


class ProjectTaskAttachment(SQLModel, table=True):
    """Model for task attachments"""
    __tablename__ = "task_attachments"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="project_tasks.id", index=True)
    file_url: str = Field(min_length=1)
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    uploaded_by: int = Field(foreign_key="users.id", index=True)
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
      # Relationships
    task: ProjectTask = Relationship(back_populates="attachments")
    uploader: "User" = Relationship()


class ProjectTaskExternalLink(SQLModel, table=True):
    """Model for task external links"""
    __tablename__ = "task_external_links"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="project_tasks.id", index=True)
    url: str = Field(min_length=1)
    url_description: Optional[str] = None
    uploaded_by: int = Field(foreign_key="users.id", index=True)
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    task: ProjectTask = Relationship(back_populates="external_links")
    uploader: "User" = Relationship()


# Request/Response models
class TaskStatusCreate(TaskStatusBase):
    """Schema for creating a new task status"""
    pass


class TaskStatusUpdate(SQLModel):
    """Schema for updating a task status"""
    name: Optional[TaskStatusEnum] = None


class TaskStatusPublic(TaskStatusBase):
    """Public schema for task statuses"""
    id: int


class ProjectTaskCreate(SQLModel):
    """Schema for creating a new project task"""
    project_id: int
    template_task_id: Optional[int] = None
    is_from_template: bool = False
    name: str = Field(min_length=1, max_length=200)
    instruction: Optional[str] = None
    assignee_id: Optional[int] = None
    deadline: Optional[date] = None
    priority_id: int
    status_id: int


class ProjectTaskUpdate(SQLModel):
    """Schema for updating a project task"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    instruction: Optional[str] = None
    assignee_id: Optional[int] = None
    deadline: Optional[date] = None
    priority_id: Optional[int] = None
    status_id: Optional[int] = None


class ProjectTaskPublic(SQLModel):
    """Public schema for project tasks"""
    id: int
    project_id: int
    template_task_id: Optional[int]
    is_from_template: bool
    name: str
    instruction: Optional[str]
    assignee_id: Optional[int]
    deadline: Optional[date]
    priority_id: int
    status_id: int
    created_by: Optional[int]
    created_at: datetime
    
    
class ProjectTaskPublicWithUser(SQLModel):
    """Public schema for project tasks"""
    id: int
    project_id: int
    template_task_id: Optional[int]
    is_from_template: bool
    name: str
    instruction: Optional[str]
    assignee_id: Optional[int]
    deadline: Optional[date]
    priority_id: int
    status_id: int
    created_by: Optional[int]
    created_at: datetime
    user: Optional[UserPublic]


class ProjectTaskWithDetails(ProjectTaskPublic):
    """Extended project task schema with related details"""
    project_title: str
    template_task_name: Optional[str]
    assignee_name: Optional[str]
    creator_name: Optional[str]
    priority_name: str
    status_name: str


class ProjectTaskAttachmentCreate(SQLModel):
    """Schema for creating a task attachment"""
    task_id: int
    file_url: str
    file_name: Optional[str] = None
    file_type: Optional[str] = None


class ProjectTaskAttachmentUpdate(SQLModel):
    """Schema for updating a task attachment"""
    file_url: Optional[str] = None
    file_name: Optional[str] = None
    file_type: Optional[str] = None


class ProjectTaskAttachmentPublic(SQLModel):
    """Public schema for task attachments"""
    id: int
    task_id: int
    file_url: str
    file_name: Optional[str]
    file_type: Optional[str]
    uploaded_by: int
    uploaded_at: datetime


class ProjectTaskExternalLinkCreate(SQLModel):
    """Schema for creating a task external link"""
    task_id: int
    url: str
    url_description: Optional[str] = None


class ProjectTaskExternalLinkUpdate(SQLModel):
    """Schema for updating a task external link"""
    url: Optional[str] = None
    url_description: Optional[str] = None


class ProjectTaskExternalLinkPublic(SQLModel):
    """Public schema for task external links"""
    id: int
    task_id: int
    url: str
    url_description: Optional[str]
    uploaded_by: int
    uploaded_at: datetime


class TaskWithDetails(BaseModel):
    tasks: List[ProjectTaskPublicWithUser]


class MyTaskResponse(SQLModel):
    """Response model for user's assigned tasks with project and channel details"""
    channel_name: str
    channel_logo: Optional[str]
    project_name: str
    task: ProjectTaskPublic


class MyTasksListResponse(SQLModel):
    """Response model for list of user's assigned tasks"""
    tasks: List[MyTaskResponse]


class DeliveryLink(BaseModel):
    url: str
    url_description: Optional[str] = None


class TaskAttachmentsAndLinksResponse(SQLModel):
    """Response model for task attachments and external links"""
    user: UserPublic
    attachments: List[ProjectTaskAttachmentPublic] = Field(default_factory=list)
    external_links: List[ProjectTaskExternalLinkPublic] = Field(default_factory=list)