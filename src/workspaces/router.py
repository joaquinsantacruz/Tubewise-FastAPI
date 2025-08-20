from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from src.auth.utils import get_current_user
from src.db import get_session
from src.users.models import User
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
from src.workspaceChannels.schemas import (ChannelUserPublic,
                                           WorkspaceChannelMinimal,
                                           WorkspaceChannelWithUsers)
from src.workspaces.models import Workspace
from src.workspaces.schemas import (WorkspaceCreate, WorkspacePublic,
                                    WorkspaceWithChannels,
                                    WorkspaceWithChannelsAndUsers)

router = APIRouter()


@router.get("/my-workspaces", response_model=List[WorkspaceWithChannels], status_code=status.HTTP_200_OK)
def get_my_workspace_channels(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all workspaces the current user owns or participates in, along with their channels.

    @route GET /my-workspaces
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {dict} - List of workspaces with their channels.
    """
    try:
        # Get workspaces the user owns
        owned_workspaces = session.exec(select(Workspace).where(Workspace.owner_id == current_user.id)).all()
        
        # Get workspaces where user is a participant (channel manager or collaborator)
        # Get all channels where the user is a member
        user_channels = session.exec(
            select(ChannelUser.channel_id).where(ChannelUser.user_id == current_user.id)
        ).all()
        
        channel_ids = [channel_id for channel_id in user_channels]
        
        # Get workspaces for these channels
        participated_workspaces = []
        if channel_ids:
            participated_channels = session.exec(
                select(WorkspaceChannel).where(WorkspaceChannel.id.in_(channel_ids))
            ).all()
            
            # Get unique workspace IDs
            workspace_ids = set(channel.workspace_id for channel in participated_channels)
            if workspace_ids:
                participated_workspaces = session.exec(
                    select(Workspace).where(Workspace.id.in_(workspace_ids))
                ).all()
        
        # Combine and deduplicate workspaces
        all_workspaces = list(owned_workspaces) + list(participated_workspaces)
        unique_workspaces = {workspace.id: workspace for workspace in all_workspaces}.values()
        
        if not unique_workspaces:
            return []

        result = []
        for workspace in unique_workspaces:
            # Get all channels in this workspace
            channels = session.exec(
                select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace.id)
            ).all()

            channels_data = []
            for channel in channels:
                channels_data.append(
                    WorkspaceChannelMinimal(
                        id=channel.id,
                        channel_name=channel.channel_name,
                        logo=channel.logo
                    )
                )

            result.append(
                WorkspaceWithChannels(
                    id=workspace.id,
                    name=workspace.name,
                    owner_id=workspace.owner_id,
                    channels=channels_data
                )
            )

        return result
        
    except Exception as e:
        # Log the error for debugging
        print(f"Error in get_my_workspace_channels: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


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


@router.post("/", response_model=WorkspacePublic, status_code=status.HTTP_201_CREATED)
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


@router.patch("/{workspace_id}", response_model=WorkspacePublic, status_code=status.HTTP_200_OK)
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


@router.delete("/{workspace_id}",response_model=None, status_code=status.HTTP_204_NO_CONTENT)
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


@router.get("/{workspace_id}/workspace_channels", response_model=WorkspaceWithChannels, status_code=status.HTTP_200_OK)
def get_workspace_channels(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get workspace info and all channels in a workspace.

    @route GET /{workspace_id}/workspace_channels
    @param {int} workspace_id - ID of the workspace.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {dict} - Workspace info with channels.
    @throws {404} - If the workspace is not found.
    """
    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")

    channels = session.exec(select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)).all()
    
    channels_data = [
        WorkspaceChannelMinimal(
            id=channel.id,
            channel_name=channel.channel_name,
            logo=channel.logo
        )
        for channel in channels
    ]

    return WorkspaceWithChannels(
        id=workspace.id,
        name=workspace.name,
        owner_id=workspace.owner_id,
        channels=channels_data
    )
    

@router.get("/{workspace_id}/workspace_channels/users", response_model=WorkspaceWithChannelsAndUsers, status_code=status.HTTP_200_OK)
def get_workspace_channels_users(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get workspace info, all channels and their users.

    @route GET /workspace-channel/{workspace_id}/workspace_channels/users
    @param {int} workspace_id - ID of the workspace.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {dict} - Workspace info with channels and their users.
    @throws {404} - If the workspace is not found.
    """
    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")

    channels = session.exec(select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)).all()
    
    result = []
    for channel in channels:
        users_query = select(User).join(ChannelUser).where(ChannelUser.channel_id == channel.id)
        channel_users = session.exec(users_query).all()

        channel_data = WorkspaceChannelWithUsers(
            id=channel.id,
            channel_name=channel.channel_name,
            logo=channel.logo,
            users=[
                ChannelUserPublic(
                    id=user.id,
                    name=user.name,
                    email=user.email,
                    profile_picture=user.profile_picture
                )
                for user in channel_users
            ]
        )
        result.append(channel_data)

    return WorkspaceWithChannelsAndUsers(
        id=workspace.id,
        name=workspace.name,
        owner_id=workspace.owner_id,
        channels=result
    )