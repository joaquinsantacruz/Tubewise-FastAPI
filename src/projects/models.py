from datetime import date
from typing import Optional, List
from sqlmodel import Field, SQLModel, Relationship

from src.tags.models import ProjectTag


class ProjectDetail(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    idea_id: int = Field(foreign_key="project.idea_id", unique=True)
    publish_date: date = Field(default=None, nullable=True)
    reschedulable: bool = Field(default=True)
    steps_amount: int = Field(default=0)

    files: List["ProjectFile"] = Relationship(back_populates="project")
    tags: List[ProjectTag] = Relationship(back_populates="project")

class ProjectFile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    file_name: str = Field(index=True, max_length=60)
    file_path: str = Field(max_length=255)
    project_id: int = Field(foreign_key="project.id")

    project: ProjectDetail = Relationship(back_populates="files")