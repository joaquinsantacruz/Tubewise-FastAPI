from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from typing import List

from src.auth.utils import get_current_user
from src.workspaceChannels.models import WorkspaceChannel, WorkspaceChannelCreate, WorkspaceChannelPublic, WorkspaceChannelUpdate, ChannelUser
from src.db import get_session
from src.users.models import User

router = APIRouter()


@router.get("/{channel_id}", response_model=WorkspaceChannelPublic, status_code=status.HTTP_200_OK)
def get_channel(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get information about a specific channel"""
    channel = session.get(WorkspaceChannel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == channel_id) & 
        (ChannelUser.user_id == current_user.id)
    )
    user_member = session.exec(query).first()
    if not user_member:
        raise HTTPException(status_code=403, detail="You do not have access to this channel")
    
    return channel


@router.patch("/{channel_id}", response_model=WorkspaceChannelPublic, status_code=status.HTTP_200_OK)
def update_channel(
    channel_id: int,
    channel: WorkspaceChannelUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Update channel information. Only the creator can update."""
    # Check if the channel exists
    db_channel = session.get(WorkspaceChannel, channel_id)
    if not db_channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    
    # Check if the user is the creator of the channel
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == channel_id) & 
        (ChannelUser.user_id == current_user.id) &
        (ChannelUser.creator == True)
    )
    is_creator = session.exec(query).first()
    if not is_creator:
        raise HTTPException(status_code=403, detail="Only the creator can update the channel")
    
    # Update the channel with non-null fields
    channel_data = channel.model_dump(exclude_unset=True)
    db_channel.sqlmodel_update(channel_data)
    session.add(db_channel)
    session.commit()
    session.refresh(db_channel)
    
    return db_channel


@router.delete("/{channel_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_channel(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Delete a channel. Only the creator can delete it."""
    # Check if the channel exists
    db_channel = session.get(WorkspaceChannel, channel_id)
    if not db_channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    
    # Check if the user is the creator of the channel
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == channel_id) & 
        (ChannelUser.user_id == current_user.id) &
        (ChannelUser.creator == True)
    )
    is_creator = session.exec(query).first()
    if not is_creator:
        raise HTTPException(status_code=403, detail="Only the creator can delete the channel")
    
    # Delete user-channel relationships first (due to foreign key constraint)
    user_channel_query = select(ChannelUser).where(ChannelUser.channel_id == channel_id)
    user_channel_records = session.exec(user_channel_query).all()
    for record in user_channel_records:
        session.delete(record)
    
    # Now delete the channel
    session.delete(db_channel)
    session.commit()
    
    return None


# Endpoints para la gestión de usuarios en canales

@router.delete("/{channel_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_user_from_channel(
    channel_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Remove a user from a channel. A user can remove themselves,
    or a creator can remove other users."""
    # Check if the channel exists
    db_channel = session.get(WorkspaceChannel, channel_id)
    if not db_channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    
    # Check if the user to be removed exists in the channel
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == channel_id) & 
        (ChannelUser.user_id == user_id)
    )
    user_to_remove = session.exec(query).first()
    if not user_to_remove:
        raise HTTPException(status_code=404, detail="User not found in the channel")
    
    # Check permissions: self-removal or having appropriate permissions
    is_self = current_user.id == user_id
    
    if not is_self:
        # Check if the current user is creator of the channel
        query = select(ChannelUser).where(
            (ChannelUser.channel_id == channel_id) & 
            (ChannelUser.user_id == current_user.id) &
            (ChannelUser.creator == True)
        )
        has_permission = session.exec(query).first()
        if not has_permission:
            raise HTTPException(status_code=403, detail="You do not have permission to remove users from this channel")
        
        # Do not allow removing the original creator
        query = select(ChannelUser).where(
            (ChannelUser.channel_id == channel_id) & 
            (ChannelUser.creator == True)
        )
        creator = session.exec(query).first()
        
        if creator and creator.user_id == user_id:
            raise HTTPException(status_code=403, detail="Cannot remove the original creator of the channel")
    
    # Remove the user from the channel
    session.delete(user_to_remove)
    session.commit()
    
    return None


@router.get("/{channel_id}/users", response_model=List[dict])
def get_channel_users(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get all users of a channel."""
    # Check if the channel exists
    db_channel = session.get(WorkspaceChannel, channel_id)
    if not db_channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    
    # Check if the user has access to the channel
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == channel_id) & 
        (ChannelUser.user_id == current_user.id)
    )
    user_member = session.exec(query).first()
    if not user_member:
        raise HTTPException(status_code=403, detail="You do not have access to this channel")
    
    # Get all users of the channel with their roles
    query = select(User, ChannelUser.role).join(
        ChannelUser, User.id == ChannelUser.user_id
    ).where(ChannelUser.channel_id == channel_id)
    
    result = []
    for user, role in session.exec(query):
        user_dict = user.to_dict()
        user_dict["role"] = role
        result.append(user_dict)
    
    return result


@router.post("/", response_model=WorkspaceChannelPublic, status_code=status.HTTP_201_CREATED)
def create_channel(
    channel: WorkspaceChannelCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Create a new channel. The creator is automatically added as a member."""
    
    channel_data = channel.model_dump()

    db_channel = WorkspaceChannel(
        workspace_id=channel_data['workspace_id'],
        channel_name=channel_data['channel_name'],
    )

    # Add the channel to the database
    session.add(db_channel)
    session.flush()
    
    # Add the creator as a member of the channel
    channel_user = ChannelUser(
        channel_id=db_channel.id, 
        user_id=current_user.id, 
        role_id=1
    )
    session.add(channel_user)

    session.commit()
    session.refresh(db_channel)
    
    return db_channel