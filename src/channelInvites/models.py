from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class ChannelInvite(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    user_email: str
    invite_code: str = Field(unique=True)

    channel_id: int = Field(foreign_key="channel.id")

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    class Config:
        table_name = "channelinvite"
