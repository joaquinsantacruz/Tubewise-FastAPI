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
    """
    Get information about a specific workspace.

    @route GET /{workspace_id}
    @param {int} workspace_id - ID of the workspace to retrieve.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspacePublic} - Workspace information.
    @throws {404} - If the workspace is not found.
    """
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
    """
    Create a new workspace.

    @route POST /create
    @param {WorkspaceCreate} new_workspace - Data for creating the workspace.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspacePublic} - Newly created workspace.
    """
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
    """
    Update an existing workspace. Only the owner can update it.

    @route PATCH /update/{workspace_id}
    @param {int} workspace_id - ID of the workspace to update.
    @param {WorkspaceCreate} workspace_data - New data to update the workspace.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspacePublic} - Updated workspace information.
    @throws {404} - If the workspace is not found.
    @throws {403} - If the user is not the owner of the workspace.
    """
    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    if workspace.owner_id != current_user.id:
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
    """
    Delete a workspace. Only the owner can delete it.

    @route DELETE /delete/{workspace_id}
    @param {int} workspace_id - ID of the workspace to delete.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {dict} - Success message.
    @throws {404} - If the workspace is not found.
    @throws {403} - If the user is not the owner of the workspace.
    """
    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    if workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this workspace")

    session.delete(workspace)
    session.commit()

    return {"detail": "Workspace deleted successfully"}



