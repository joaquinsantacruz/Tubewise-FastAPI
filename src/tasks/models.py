from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import date, datetime
from enum import IntEnum

class TaskPriority(int, IntEnum):
    low = 1
    medium = 2
    high = 3


class TaskStatus(int, IntEnum):
    not_started = 1
    in_progress = 2
    completed = 3


class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None

    priority: TaskPriority = Field(default=TaskPriority.medium)
    status: TaskStatus = Field(default=TaskStatus.not_started)

    channel_id: int = Field(foreign_key="channel.id")
    related_video_project: Optional[int] = Field(default=None, foreign_key="videoidea.id")
    created_by: int = Field(foreign_key="user.id")

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    users: List["User"] = Relationship(
        back_populates="tasks", link_model="UserTaskLink"
    )
