from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlmodel import Session, select
from typing import List, Optional
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from src.auth.utils import get_current_user
from src.workspaceChannelInvites.models import WorkspaceChannelInvite, InviteStatus, WorkspaceChannelInviteCreate, WorkspaceChannelInvitePublic
from src.workspaceChannels.models import ChannelUserCreate, ChannelUser
from src.users.models import User
from src.db import get_session
from src.users.models import User
from common.mail.mail_service import send_email

router = APIRouter()

@router.get("/invite/received", response_model=List[WorkspaceChannelInvitePublic])
def get_received_invites(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all invites received by the current user based on their email.

    @route GET /invite/received
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {List[WorkspaceChannelInvitePublic]} - List of received invites.
    """
    statement = select(WorkspaceChannelInvite).where(
        WorkspaceChannelInvite.user_invited_email == current_user.email
    )

    invites = session.exec(statement).all()

    return invites


@router.get("/invite/send/{workspace_owner_id}", response_model=List[WorkspaceChannelInvitePublic])
def get_invites(
    workspace_owner_id: int,
    channel: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all invites sent by a specific workspace owner. Optionally filter by channel.

    @route GET /invite/send/{workspace_owner_id}
    @param {int} workspace_owner_id - ID of the workspace owner.
    @param {Optional[int]} channel - Optional ID of the workspace channel to filter.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {List[WorkspaceChannelInvitePublic]} - List of sent invites.
    """
    statement = select(WorkspaceChannelInvite).where(
        WorkspaceChannelInvite.workspace_owner_id == workspace_owner_id
    )

    if channel is not None:
        statement = statement.where(
            WorkspaceChannelInvite.workspace_channel_id == channel
        )

    invites = session.exec(statement).all()

    return invites

@router.post("/invite/", response_model=WorkspaceChannelInvitePublic, status_code=status.HTTP_201_CREATED)
async def invite_user_to_workspace(
    invite_data: WorkspaceChannelInviteCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    Create and send an invite to a user's email to join a workspace channel.

    @route POST /invite/
    @param {WorkspaceChannelInviteCreate} invite_data - Data for creating the invite.
    @param {BackgroundTasks} background_tasks - Background task manager.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspaceChannelInvitePublic} - Newly created invite.
    """
    invite_data_values = invite_data.model_dump()

    invite_data_values["invite_token"] = uuid4().hex[:9]

    invite_data_values["expires_at"] = datetime.now(timezone.utc) + timedelta(days=7)

    invite = WorkspaceChannelInvite(
        **invite_data_values,
        workspace_owner_id=current_user.id,
        status=InviteStatus.Pending.value
    )

    await send_email(
        subject="Workspace Invite - Tubewise",
        recipients=[invite.user_invited_email],
        template_key="email-templates/workspace_channel_invite.html",
        template_body={"invite_code": invite.invite_token},
        background_tasks=background_tasks
    )


    session.add(invite)
    session.commit()
    session.refresh(invite)  

    return invite


@router.delete("/invite/{invite_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invite(
    invite_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Delete an invite. Only the creator of the invite can delete it.

    @route DELETE /invite/{invite_id}
    @param {int} invite_id - ID of the invite to delete.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {None}
    @throws {404} - If the invite is not found.
    @throws {403} - If the user is not authorized to delete the invite.
    """
    invite = session.get(WorkspaceChannelInvite, invite_id)

    if not invite:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite not found")
    if invite.user_creator_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this invite")
    
    session.delete(invite)
    session.commit()
    return



@router.patch("/invite/{invite_token}/accept", response_model=WorkspaceChannelInvitePublic)
def accept_invite(
    invite_token: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Accept an invite to join a workspace channel.

    @route PATCH /invite/{invite_token}/accept
    @param {str} invite_token - Invite token to accept.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspaceChannelInvitePublic} - Updated invite with accepted status.
    @throws {404} - If the invite or user is not found.
    @throws {403} - If the user is not authorized to accept the invite.
    """
    statement = select(WorkspaceChannelInvite).where(WorkspaceChannelInvite.invite_token ==invite_token)
    invite = session.exec(statement).first()

    if not invite:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite not found")

    user_statement = select(User).where(User.email == invite.user_invited_email)
    invited_user = session.exec(user_statement).first()

    if not invited_user:
        raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
            "user_id": current_user.id,
            "user_email": current_user.email,
            "user": invite.user_invited_email
        }
    )

    if current_user.id != invited_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not invited")
    
    channel_user = ChannelUser(
        channel_id=invite.workspace_channel_id,
        user_id=invited_user.id,
        role_id=2,
        joined_at=datetime.now(timezone.utc)
    )
    
    session.add(channel_user)
    
    invite.status = InviteStatus.Accepted.value 
    session.add(invite)
    session.commit()
    session.refresh(invite)

    return invite


@router.patch("/invite/{invite_token}/decline", response_model=WorkspaceChannelInvitePublic)
def decline_invite(
    invite_token: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Decline an invite to join a workspace channel.

    @route PATCH /invite/{invite_token}/decline
    @param {str} invite_token - Invite token to decline.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspaceChannelInvitePublic} - Updated invite with declined status.
    @throws {404} - If the invite or user is not found.
    @throws {403} - If the user is not authorized to decline the invite.
    """
    statement = select(WorkspaceChannelInvite).where(WorkspaceChannelInvite.invite_token == invite_token)
    invite = session.exec(statement).first()

    if not invite:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite not found")

    user_statement = select(User).where(User.email == invite.user_invited_email)
    invited_user = session.exec(user_statement).first()

    if not invited_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "user_id": current_user.id,
                "user_email": current_user.email,
                "invite_user_email": invite.user_invited_email
            }
        )

    if current_user.id != invited_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not invited")

   
    invite.status = InviteStatus.DECLINED.value
    session.add(invite)
    session.commit()
    session.refresh(invite)

    return invite
