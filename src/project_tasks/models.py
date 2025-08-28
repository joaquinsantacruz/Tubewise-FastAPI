from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Column, Integer, ForeignKey, Index

from pydantic import BaseModel
from sqlmodel import Field, Relationship, SQLModel

from src.project_tasks.enums import TaskStatusEnum
from src.users.models import User

if TYPE_CHECKING:
    from src.priorities.models import Priority
    from src.projects.models import Project
    from src.template_tasks.models import TemplateTask


class TaskStatus(SQLModel, table=True):
    """Model for task statuses"""
    __tablename__ = "task_statuses"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: TaskStatusEnum


class ProjectTask(SQLModel, table=True):
    __tablename__ = "project_tasks"

    id: Optional[int] = Field(default=None, primary_key=True)

    # FK con CASCADE (sin index=True aquí)
    project_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        )
    )

    template_task_id: Optional[int] = Field(default=None, foreign_key="template_tasks.id", index=True)
    is_from_template: bool = Field(default=False)
    name: str = Field(min_length=1, max_length=200)
    instruction: Optional[str] = Field(default=None)
    assignee_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    deadline: Optional[date] = None
    priority_id: int = Field(default=1, foreign_key="priorities.id", index=True)
    status_id: int = Field(default=1, foreign_key="task_statuses.id", index=True)
    created_by: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    order: Optional[int] = Field(default=None, index=True)

    # Rels
    project: "Project" = Relationship(back_populates="tasks")
    template_task: Optional["TemplateTask"] = Relationship(back_populates="project_tasks")
    assignee: Optional["User"] = Relationship(sa_relationship_kwargs={"foreign_keys": "[ProjectTask.assignee_id]"})
    creator: Optional["User"] = Relationship(sa_relationship_kwargs={"foreign_keys": "[ProjectTask.created_by]"})
    priority: "Priority" = Relationship()
    status: "TaskStatus" = Relationship()
    attachments: List["ProjectTaskAttachment"] = Relationship(
        back_populates="task",
        passive_deletes=True
    )
    external_links: List["ProjectTaskExternalLink"] = Relationship(
        back_populates="task",
        passive_deletes=True
    )
    delivery_messages: List["DeliveryMessage"] = Relationship(back_populates="task")

    # crea el índice aquí
    __table_args__ = (
        Index("ix_project_tasks_project_id", "project_id"),
    )


class ProjectTaskAttachment(SQLModel, table=True):
    """Model for task attachments"""
    __tablename__ = "task_attachments"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    delivery_message_id: Optional[int] = Field(foreign_key="deliverymessage.id")
    task_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("project_tasks.id", ondelete="CASCADE"),
            nullable=False
        )
    )
    s3_key: str = Field(min_length=1)
    file_name: str = Field(min_length=1)
    file_type: Optional[str] = None
    file_size: Optional[int] = None
    uploaded_by: int = Field(foreign_key="users.id", index=True)
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    task: ProjectTask = Relationship(back_populates="attachments")
    uploader: "User" = Relationship()
    delivery_message: Optional["DeliveryMessage"] = Relationship(back_populates="attachments")


class ProjectTaskExternalLink(SQLModel, table=True):
    """Model for task external links"""
    __tablename__ = "task_external_links"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    delivery_message_id: Optional[int] = Field(foreign_key="deliverymessage.id")
    task_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("project_tasks.id", ondelete="CASCADE"),
            nullable=False
        )
    )
    url: str = Field(min_length=1)
    url_description: Optional[str] = None
    uploaded_by: int = Field(foreign_key="users.id", index=True)
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    task: ProjectTask = Relationship(back_populates="external_links")
    uploader: "User" = Relationship()
    delivery_message: Optional["DeliveryMessage"] = Relationship(back_populates="external_links")

class RequestModificationPayload(BaseModel):
    text: Optional[str] = None

# Request/Response models
