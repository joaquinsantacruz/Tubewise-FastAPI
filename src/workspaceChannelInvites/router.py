from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlmodel import Session, select
from typing import List, Optional
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from src.auth.utils import get_current_user
from src.workspaceChannelInvites.models import WorkspaceChannelInvite, InviteStatus, WorkspaceChannelInviteCreate, WorkspaceChannelInvitePublic, WorkspaceChannelInvitePublicSend, WorkspaceChannelInvitePublicWithoutWorkspaceId
from src.workspaceChannels.models import ChannelUser
from src.users.models import User
from src.db import get_session
from src.workspaceChannels.utils import get_workspace_id_by_workspacechannel
from src.users.models import User
from src.roles.models import Role
from common.mail.mail_service import send_email
from src.chat.utils import create_dm_threads_for_new_user
from src.workspaceChannelInvites.utils import to_utc
router = APIRouter()

from sqlmodel import select
from sqlalchemy.orm import selectinload  


@router.get("/received", response_model=List[WorkspaceChannelInvitePublic], status_code=status.HTTP_200_OK)
def get_received_invites(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all invites received by the current user based on their email.
    """
    statement = (
        select(WorkspaceChannelInvite)
        .where(
            WorkspaceChannelInvite.user_invited_email == current_user.email,
            WorkspaceChannelInvite.status == "Pending"  
        )
        .options(selectinload(WorkspaceChannelInvite.workspace_channel))  
    )

    invites = session.exec(statement).all()
    return invites

@router.get("/channel/send/", response_model=List[WorkspaceChannelInvitePublicWithoutWorkspaceId])
def get_invites(
    channel: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all invites sent by a specific workspace owner. Optionally filter by channel.
    """
    statement = select(WorkspaceChannelInvite)

    if channel is not None:
        statement = statement.where(
            WorkspaceChannelInvite.workspace_channel_id == channel
        )

    invites = session.exec(statement).all()
    return invites
  
@router.post("/", response_model=WorkspaceChannelInvitePublicSend, status_code=status.HTTP_201_CREATED)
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
    now = datetime.now(timezone.utc)

    invite_data_values = invite_data.model_dump()
    
    channel_manager_role_id = session.exec(
      select(Role.id).where(Role.name == "channel_manager")
    ).first()
    
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == invite_data.workspace_channel_id) & 
        (ChannelUser.user_id == current_user.id) &
        (ChannelUser.role_id == channel_manager_role_id)
    )
    is_channel_manager = session.exec(query).first()
    if not is_channel_manager:
        raise HTTPException(status_code=403, detail="Only the channel manager can send invites")

    # Fetch most recent invite
    result = session.execute(
        select(WorkspaceChannelInvite).where(
            WorkspaceChannelInvite.user_invited_email == invite_data.user_invited_email,
            WorkspaceChannelInvite.workspace_channel_id == invite_data.workspace_channel_id
        ).order_by(WorkspaceChannelInvite.created_at.desc())
    )
    existing_invite = result.scalars().first()

    if existing_invite:
        if existing_invite.status == InviteStatus.Accepted:
            raise HTTPException(
                status_code=400,
                detail="User is already a member of this workspace channel."
            )

        if existing_invite.status == InviteStatus.Denied:
            raise HTTPException(
                status_code=403,
                detail="User has declined the invite."
            )

        expires_at = to_utc(existing_invite.expires_at)
        now = to_utc(now)

        if expires_at < now:
            existing_invite.invite_token = uuid4().hex[:9]
            existing_invite.expires_at = now + timedelta(days=7)
            existing_invite.last_sent_at = now
            existing_invite.created_at = now
            existing_invite.updated_at = now
            existing_invite.status = InviteStatus.Pending.value

            await send_email(
                subject="New Workspace Invite - Tubewise",
                recipients=[existing_invite.user_invited_email],
                template_key="email-templates/workspace_channel_invite.html",
                template_body={"invite_code": existing_invite.invite_token},
                background_tasks=background_tasks
            )

            session.add(existing_invite)
            session.commit()
            session.refresh(existing_invite)
            return existing_invite

        if existing_invite.last_sent_at and (
            now - to_utc(existing_invite.last_sent_at) < timedelta(hours=24)
        ):
            raise HTTPException(
                status_code=400,
                detail="Invite was already sent recently. Try again after 24 hours."
            )
        existing_invite.last_sent_at = now

        await send_email(
            subject="Resent Workspace Invite - Tubewise",
            recipients=[existing_invite.user_invited_email],
            template_key="email-templates/workspace_channel_invite.html",
            template_body={"invite_code": existing_invite.invite_token},
            background_tasks=background_tasks
        )

        session.add(existing_invite)
        session.commit()
        session.refresh(existing_invite)
        return existing_invite

    invite_token = uuid4().hex[:9]
    
    invite = WorkspaceChannelInvite(
        **invite_data_values,
        invite_token=invite_token,
        expires_at=now + timedelta(days=7),
        last_sent_at=now,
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


@router.delete("/{invite_id}", status_code=status.HTTP_204_NO_CONTENT)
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


@router.patch("/{invite_token}/accept", response_model=WorkspaceChannelInvitePublic, status_code=status.HTTP_200_OK)
def accept_invite(
    invite_token: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
        statement = select(WorkspaceChannelInvite).where(WorkspaceChannelInvite.invite_token == invite_token)
        invite = session.exec(statement).first()
        if not invite:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite not found")
        
        now = datetime.now(timezone.utc)
        if to_utc(invite.expires_at) < to_utc(now):
           raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invite has expired"
        )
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

        existing = session.exec(
            select(ChannelUser).where(
                ChannelUser.channel_id == invite.workspace_channel_id,
                ChannelUser.user_id == invited_user.id
            )
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User is already a member of this channel"
            )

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
        
        workspace_id = get_workspace_id_by_workspacechannel(invite.workspace_channel_id, session)
        create_dm_threads_for_new_user(
            new_user_id=invited_user.id,
            channel_id=invite.workspace_channel_id,
            workspace_id=workspace_id,
            session=session
        )
        session.commit()
        
        
        return WorkspaceChannelInvitePublic(
            id=invite.id,
            workspace_id=workspace_id,
            user_invited_email=invite.user_invited_email,
            workspace_channel_id=invite.workspace_channel_id,
            invite_token=invite.invite_token,
            status=invite.status,
            created_at=invite.created_at,
            expires_at=invite.expires_at,
            updated_at=invite.updated_at,
        )

   


@router.patch("/{invite_token}/decline", response_model=WorkspaceChannelInvitePublic, status_code=status.HTTP_200_OK)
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
    now = datetime.now(timezone.utc)
    if to_utc(invite.expires_at) < to_utc(now):
           raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invite has expired"
        )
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

   
    invite.status = InviteStatus.Denied.value
    session.add(invite)
    session.commit()
    session.refresh(invite)
    
    workspace_id = get_workspace_id_by_workspacechannel(invite.workspace_channel_id, session)
    
    return WorkspaceChannelInvitePublic(
    **invite.model_dump(),
    workspace_id=workspace_id
    )

