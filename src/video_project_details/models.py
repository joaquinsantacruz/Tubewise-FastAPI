from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
from src.tags.models import ProjectTagLink


class VideoProjectDetail(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    video_project_id: int = Field(foreign_key="videoidea.id")
    publish_date: Optional[datetime] = None
    notes: Optional[str] = None

    files: List["VideoProjectFile"] = Relationship(back_populates="project")

    tags: List["Tag"] = Relationship(
        back_populates="projects",
        link_model=ProjectTagLink
    )

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
