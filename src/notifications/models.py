from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime
from enum import IntEnum


class NotificationType(int, IntEnum):
    info = 1
    invite = 2


class Notification(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id")

    text: str
    type: NotificationType = Field(default=NotificationType.info)

    invite_code: Optional[str] = None

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
