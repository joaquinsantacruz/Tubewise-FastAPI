from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlmodel import Session, select
from typing import List

from src.auth.utils import get_current_user
from src.workspaces.models import Workspace, WorkspacePublic, WorkspaceCreate
from src.db import get_session
from src.users.models import User
from common.mail.mail_service import send_email

router = APIRouter()


@router.get("/{workspace_id}", response_model=WorkspacePublic, status_code=status.HTTP_200_OK)
def get_workspace(
        workspace_id: int,
        current_user: User = Depends(get_current_user),
        session: Session = Depends(get_session)
):
    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    return workspace


@router.post("/create", response_model=WorkspacePublic, status_code=status.HTTP_201_CREATED)
def create_workspace(
    new_workspace: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    
    workspace = Workspace(
        **new_workspace.model_dump(),  
        owner_id=current_user.id       
    )
    
    session.add(workspace)
    session.commit()
    session.refresh(workspace)
    
    return workspace


@router.patch("/update/{workspace_id}", response_model=WorkspacePublic, status_code=status.HTTP_200_OK)
def update_workspace(
    workspace_id: int,
    workspace_data: WorkspaceCreate, 
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    if workspace.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this workspace")

    for key, value in workspace_data.dict(exclude_unset=True).items():
        setattr(workspace, key, value)

    session.add(workspace)
    session.commit()
    session.refresh(workspace)

    return workspace


@router.delete("/delete/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    if workspace.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this workspace")

    session.delete(workspace)
    session.commit()

    return {"detail": "Workspace deleted successfully"}



