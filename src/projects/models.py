from datetime import date
from typing import Optional, List
from sqlmodel import Field, SQLModel, Relationship
from enum import IntEnum
import sqlalchemy as sa

from src.tags.models import ProjectTag
from src.ideas.models import Idea
from src.tasks.models import Task

class ProjectStatus(IntEnum):
    PENDING = 0
    IN_PROGRESS = 1
    COMPLETED = 2

class ProjectBase(SQLModel):
    publish_date: Optional[date] = Field(default=None, nullable=True)
    reschedulable: bool = Field(default=True)
    steps_amount: int = Field(default=0)
    status: ProjectStatus = Field(
        default=ProjectStatus.PENDING,
        sa_column=sa.Column(sa.Integer, nullable=False)
    )

class ProjectDetail(ProjectBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    idea_id: int = Field(foreign_key="project.idea_id", unique=True, index=True)

    idea: "Idea" = Relationship(back_populates="project")
    tasks: List["Task"] = Relationship(back_populates="project")
    files: List["ProjectFile"] = Relationship(back_populates="project")
    tags: List["ProjectTag"] = Relationship(back_populates="project")

    __tablename__ = "project_details"

class ProjectDetailCreate(ProjectBase):
    idea_id: int
    publish_date: Optional[date] = None
    reschedulable: bool = True
    steps_amount: int = 0

class ProjectDetailUpdate(ProjectBase):
    publish_date: Optional[date] = None
    reschedulable: Optional[bool] = None
    steps_amount: Optional[int] = None

class ProjectDetailPublic(ProjectBase):
    id: int
    idea_id: int
    publish_date: Optional[date] = None
    reschedulable: bool = True
    steps_amount: int = 0

class ProjectFile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    file_name: str = Field(index=True, max_length=60)
    file_path: str = Field(max_length=255)
    project_id: int = Field(foreign_key="project.id")

    project: ProjectDetail = Relationship(back_populates="files")