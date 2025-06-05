from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlmodel import Session, select
from typing import List

from src.auth.utils import get_current_user
from src.workspaceChannelInvites.models import WorkspaceChannelInvite, WorkspaceChannelInviteCreate, WorkspaceChannelInvitePublic
from src.db import get_session
from src.users.models import User
from common.mail.mail_service import send_email

router = APIRouter()

@router.post("/invite/", response_model=WorkspaceChannelInvitePublic, status_code=status.HTTP_201_CREATED)
def invite_user_to_workspace(
    invite_data: WorkspaceChannelInviteCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    
    invite = WorkspaceChannelInvite.from_orm(invite_data)
    
    send_email(
        subject="Workspace Invite - Tubewise",
        recipients=[invite.user_invited_email],
        template_key="email-template/workspace_invite.html",
        template_body={"invite_token": invite.invite_token},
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
    statement = select(WorkspaceChannelInvite).where(WorkspaceChannelInvite.invite_token == invite_token)
    invite = session.exec(statement).first()

    if not invite:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite not found")
    
    invite.status = True  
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
    statement = select(WorkspaceChannelInvite).where(WorkspaceChannelInvite.invite_token == invite_token)
    invite = session.exec(statement).first()

    if not invite:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite not found")
    
    session.delete(invite)
    session.commit()

    return invite