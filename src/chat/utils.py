from sqlmodel import Session, select
from src.chat.models import ChatDMThread
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
from src.roles.models import Role, RoleEnum
from typing import List


def create_dm_threads_for_new_user(
    new_user_id: int,
    channel_id: int,
    workspace_id: int,
    session: Session
) -> List[ChatDMThread]:
    """
    Create DM threads between a new user and all channel managers in the workspace.
    
    Args:
        new_user_id: The ID of the user who just joined
        channel_id: The ID of the channel the user joined
        workspace_id: The ID of the workspace
        session: Database session
        
    Returns:
        List[ChatDMThread]: List of created DM threads
    """
    # Get all channel managers in the workspace
    workspace_channels = session.exec(
        select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)
    ).all()
    
    channel_manager_role_id = session.exec(
        select(Role.id).where(Role.name == RoleEnum.channel_manager)
    ).first()
    
    if not channel_manager_role_id:
        return []
    
    # Get all channel managers across all channels in the workspace
    channel_manager_user_ids = set()
    for channel in workspace_channels:
        channel_managers = session.exec(
            select(ChannelUser.user_id).where(
                (ChannelUser.channel_id == channel.id) &
                (ChannelUser.role_id == channel_manager_role_id)
            )
        ).all()
        channel_manager_user_ids.update([user_id for (user_id,) in channel_managers])
    
    # Remove the new user from the list if they are a channel manager
    channel_manager_user_ids.discard(new_user_id)
    
    created_threads = []
    
    # Create DM threads between the new user and each channel manager
    for manager_user_id in channel_manager_user_ids:
        # Check if DM thread already exists
        existing_thread = session.exec(
            select(ChatDMThread).where(
                (ChatDMThread.workspace_id == workspace_id) &
                (
                    ((ChatDMThread.user1_id == new_user_id) & (ChatDMThread.user2_id == manager_user_id)) |
                    ((ChatDMThread.user1_id == manager_user_id) & (ChatDMThread.user2_id == new_user_id))
                )
            )
        ).first()
        
        if not existing_thread:
            # Create new DM thread
            new_thread = ChatDMThread(
                workspace_id=workspace_id,
                user1_id=new_user_id,
                user2_id=manager_user_id
            )
            session.add(new_thread)
            created_threads.append(new_thread)
    
    return created_threads 