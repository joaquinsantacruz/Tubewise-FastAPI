from sqlmodel import SQLModel, Field, Relationship
from typing import List, Optional
from datetime import datetime
from enum import IntEnum


class IdeaPriority(int, IntEnum):
    low = 1
    medium = 2
    high = 3


class IdeaStatus(int, IntEnum):
    idea = 1
    project = 2


class VideoIdea(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    channel_id: int = Field(foreign_key="channel.id")
    title: str

    priority: IdeaPriority = Field(default=IdeaPriority.medium)
    status: IdeaStatus = Field(default=IdeaStatus.idea)

    created_by: int = Field(foreign_key="user.id")

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    categories: List["Category"] = Relationship(
        back_populates="ideas", link_model=IdeaCategoryLink
    )
