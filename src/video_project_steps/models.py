from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime
from enum import IntEnum


class StepStatus(int, IntEnum):
    pending = 1
    in_progress = 2
    completed = 3


class VideoProjectStep(SQLModel, table=True):
    video_project_details_id: int = Field(foreign_key="videoprojectdetail.id", primary_key=True)

    name: str
    status: StepStatus = Field(default=StepStatus.pending)
    order: int = 0

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
