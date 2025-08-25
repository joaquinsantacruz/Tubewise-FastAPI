from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, SQLModel
from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB

class Notification(SQLModel, table=True):
    __tablename__ = "notifications"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    channel_id: Optional[int] = Field(default=None)
    is_broadcast: bool = Field(default=False)
    type: str = Field(index=True, max_length=64)
    actor_id: Optional[int] = Field(default=None, foreign_key="users.id")
    object_type: str = Field(max_length=64)
    object_id: int
    data: Optional[dict] = Field(default=None, sa_column=Column(JSONB))
    is_read: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})