from datetime import datetime, timezone, date
from enum import Enum
from typing import List, Optional
from sqlmodel import Field, SQLModel, Relationship, Text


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


class TaskBase(SQLModel):
    """Base model for tasks"""
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, sa_column=Text())
    deadline: Optional[date] = None


class Task(TaskBase, table=True):
    """Model for tasks"""
    __tablename__ = "tasks"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id", index=True)
    assignee_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    priority_id: int = Field(foreign_key="priorities.id", index=True)
    status_id: int = Field(foreign_key="task_statuses.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project: "Project" = Relationship(back_populates="tasks")
    assignee: Optional["User"] = Relationship(sa_relationship_kwargs={"foreign_keys": "[Task.assignee_id]"})
    creator: "User" = Relationship(sa_relationship_kwargs={"foreign_keys": "[Task.created_by]"})
    priority: "Priority" = Relationship()
    status: TaskStatus = Relationship()
    attachments: List["TaskAttachment"] = Relationship(back_populates="task")
    notes: List["TaskNote"] = Relationship(back_populates="task")


class TaskAttachment(SQLModel, table=True):
    """Model for task attachments"""
    __tablename__ = "task_attachments"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id", index=True)
    file_url: str = Field(min_length=1)
    uploaded_by: int = Field(foreign_key="users.id", index=True)
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    task: Task = Relationship(back_populates="attachments")
    uploader: "User" = Relationship()


class TaskNote(SQLModel, table=True):
    """Model for task notes"""
    __tablename__ = "task_notes"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="tasks.id", index=True)
    note_text: str = Field(min_length=1, sa_column=Text())
    added_by: int = Field(foreign_key="users.id", index=True)
    added_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    task: Task = Relationship(back_populates="notes")
    author: "User" = Relationship()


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


class TaskCreate(TaskBase):
    """Schema for creating a new task"""
    project_id: int
    assignee_id: Optional[int] = None
    priority_id: int
    status_id: int


class TaskUpdate(SQLModel):
    """Schema for updating a task"""
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    assignee_id: Optional[int] = None
    deadline: Optional[date] = None
    priority_id: Optional[int] = None
    status_id: Optional[int] = None


class TaskPublic(TaskBase):
    """Public schema for tasks"""
    id: int
    project_id: int
    assignee_id: Optional[int]
    priority_id: int
    status_id: int
    created_by: int
    created_at: datetime


class TaskWithDetails(TaskPublic):
    """Extended task schema with related details"""
    project_title: str
    assignee_name: Optional[str]
    creator_name: str
    priority_name: str
    status_name: str


class TaskAttachmentCreate(SQLModel):
    """Schema for creating a task attachment"""
    task_id: int
    file_url: str


class TaskAttachmentUpdate(SQLModel):
    """Schema for updating a task attachment"""
    file_url: Optional[str] = None


class TaskAttachmentPublic(SQLModel):
    """Public schema for task attachments"""
    id: int
    task_id: int
    file_url: str
    uploaded_by: int
    uploaded_at: datetime


class TaskNoteCreate(SQLModel):
    """Schema for creating a task note"""
    task_id: int
    note_text: str


class TaskNoteUpdate(SQLModel):
    """Schema for updating a task note"""
    note_text: Optional[str] = None


class TaskNotePublic(SQLModel):
    """Public schema for task notes"""
    id: int
    task_id: int
    note_text: str
    added_by: int
    added_at: datetime
