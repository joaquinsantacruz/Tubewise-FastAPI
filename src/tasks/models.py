from datetime import datetime
from enum import IntEnum
from typing import Optional
from sqlmodel import Field, SQLModel, Relationship

from src.projects.models import ProjectDetail

class TaskStatus(IntEnum):
    PENDING = 0
    IN_PROGRESS = 1
    COMPLETED = 2

class TaskBase(SQLModel):
    title: str = Field(max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    due_date: Optional[datetime] = Field(default=None, nullable=True)
    status: TaskStatus = Field(default=TaskStatus.PENDING)

class Task(TaskBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projectdetail.id")

    project: "ProjectDetail" = Relationship(back_populates="steps")

    __tablename__ = "tasks"

class TaskCreate(TaskBase):
    project_id: int

class TaskUpdate(SQLModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[TaskStatus] = None
    order: Optional[int] = None

class TaskPublic(TaskBase):
    id: int
    project_id: int
