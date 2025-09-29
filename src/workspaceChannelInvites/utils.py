from datetime import datetime, timezone
from typing import List

from sqlmodel import Session

from src.workspaceChannelInvites.models import WorkspaceChannelInvite
from src.workspaceChannelInvites.schemas import WorkspaceChannelInvitePublic
from src.workspaceChannels.utils import get_workspace_id_by_workspacechannel


def to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        # Treat naive datetime as UTC (or use local timezone if appropriate)
        return dt.replace(tzinfo=timezone.utc)
    else:
        # Convert to UTC if already timezone-aware
        return dt.astimezone(timezone.utc)


def convert_invites_to_public(invites: List[WorkspaceChannelInvite], session: Session) -> List[WorkspaceChannelInvitePublic]:
    """
    Convert a list of WorkspaceChannelInvite objects to WorkspaceChannelInvitePublic objects.
    
    Args:
        invites: List of WorkspaceChannelInvite objects
        session: Database session
        
    Returns:
        List of WorkspaceChannelInvitePublic objects with workspace_id populated
    """
    return [convert_invite_to_public(invite, session) for invite in invites]


def convert_invite_to_public(invite: WorkspaceChannelInvite, session: Session) -> WorkspaceChannelInvitePublic:
    """
    Convert a single WorkspaceChannelInvite object to WorkspaceChannelInvitePublic object.
    
    Args:
        invite: WorkspaceChannelInvite object
        session: Database session
        
    Returns:
        WorkspaceChannelInvitePublic object with workspace_id populated
    """
    workspace_id = get_workspace_id_by_workspacechannel(invite.workspace_channel_id, session)
    return WorkspaceChannelInvitePublic(
        id=invite.id,
        user_invited_email=invite.user_invited_email,
        workspace_channel_id=invite.workspace_channel_id,
        workspace_id=workspace_id,
        invite_token=invite.invite_token,
        channel_name=invite.workspace_channel.channel_name if invite.workspace_channel else None,
        status=invite.status,
        created_at=invite.created_at,
        expires_at=invite.expires_at,
        updated_at=invite.updated_at
    )