from sqlmodel import SQLModel, Field, Relationship
from typing import Optional
from datetime import datetime


class VideoProjectFile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    video_project_id: int = Field(foreign_key="videoprojectdetail.id")

    file_name: str
    file_path: str

    project: Optional["VideoProjectDetail"] = Relationship(back_populates="files")

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
