from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime
from enum import IntEnum


class ChannelMemberRole(int, IntEnum):
    creator = 1
    collaborator = 2


class ChannelMember(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    channel_id: int = Field(foreign_key="channel.id")
    user_id: int = Field(foreign_key="user.id")

    role: ChannelMemberRole = Field(default=ChannelMemberRole.collaborator)

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
