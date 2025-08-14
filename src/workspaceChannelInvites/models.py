from datetime import datetime, timezone
from enum import Enum
from typing import Optional

import sqlalchemy as sa
from sqlmodel import Field, Relationship, SQLModel

from src.users.models import User
from src.workspaceChannels.models import (WorkspaceChannel,
                                          WorkspaceChannelMinimal)


class InviteStatus(str, Enum):
    Pending = "Pending"
    Accepted = "Accepted"
    Denied = "Denied"
    Expired = "Expired"


class WorkspaceChannelInvite(SQLModel, table=True):
    """Model for workspace channel invites"""
    __tablename__ = "workspace_channel_invites"

    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_owner_id: int = Field(foreign_key="users.id", index=True)
    user_invited_email: str = Field(nullable=False)
    workspace_channel_id: int = Field(foreign_key="workspace_channels.id", index=True)
    invite_token: str = Field(nullable=False)
    status: InviteStatus = Field(sa_column=sa.Column(sa.Enum(InviteStatus), nullable=False))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)}
    )
    last_sent_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    # Relationships
    workspace_channel: Optional["WorkspaceChannel"] = Relationship(back_populates="invites")
    user_owner: Optional["User"] = Relationship(back_populates="invites")
    __table_args__ = (sa.UniqueConstraint("workspace_channel_id", "user_invited_email", name="unique_invite"),) 

class WorkspaceChannelInviteCreate(SQLModel):
    """Schema for creating a workspace invite"""
    user_invited_email: str
    workspace_channel_id: int


class WorkspaceChannelInvitePublic(SQLModel):
    """Public schema for workspace invite"""
    id: int
    user_invited_email: str
    workspace_channel_id: int
    workspace_id: int
    invite_token: str
    status: InviteStatus
    created_at: datetime
    expires_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class WorkspaceChannelInvitePublicWithoutWorkspaceId(SQLModel):
    """Public schema for workspace invite"""
    id: int
    user_invited_email: str
    workspace_channel_id: int
    invite_token: str
    status: InviteStatus
    created_at: datetime
    expires_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class WorkspaceChannelInvitePublicSend(SQLModel):
    """Public schema for workspace invite"""
    id: int
    user_invited_email: str
    workspace_channel_id: int
    invite_token: str
    workspace_channel: WorkspaceChannelMinimal
    status: InviteStatus
    created_at: datetime
    expires_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True
