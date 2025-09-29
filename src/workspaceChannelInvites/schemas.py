from datetime import datetime

from sqlmodel import SQLModel

from src.workspaceChannels.schemas import WorkspaceChannelMinimal
from src.workspaceChannelInvites.enums import InviteStatus

class WorkspaceChannelInviteCreate(SQLModel):
    """Schema for creating a workspace invite"""
    user_invited_email: str
    workspace_channel_id: int


class WorkspaceChannelInvitePublic(SQLModel):
    """Public schema for workspace invite"""
    id: int
    user_invited_email: str
    workspace_channel_id: int
    channel_name: str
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
