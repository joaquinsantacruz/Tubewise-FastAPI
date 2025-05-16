from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
from src.projectDetails.models import VideoProjectDetail


class ProjectTagLink(SQLModel, table=True):
    tag_id: int = Field(foreign_key="tag.id", primary_key=True)
    video_project_details_id: int = Field(foreign_key="videoprojectdetail.id", primary_key=True)

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)


class Tag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    name: str
    channel_id: int = Field(foreign_key="channel.id")

    projects: List["VideoProjectDetail"] = Relationship(
        back_populates="tags",
        link_model=ProjectTagLink
    )

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    class Config:
        table_name = "tag"
