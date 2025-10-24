from fastapi import HTTPException, status
from sqlmodel import Session, select

from src.roles.enums import RoleEnum
from src.roles.models import Role
from src.workspaceChannels.models import ChannelUser


def check_user_is_channel_manager(user_id: int, channel_id: int, session: Session) -> bool:
    """
    Check if a user is a channel manager for a specific channel.
    
    Args:
        user_id: The ID of the user
        channel_id: The ID of the channel
        session: Database session
        
    Returns:
        bool: True if user is a channel manager, False otherwise
    """
    statement = select(ChannelUser).join(Role).where(
        ChannelUser.user_id == user_id,
        ChannelUser.channel_id == channel_id,
        Role.name == RoleEnum.channel_manager
    )
    result = session.exec(statement).first()
    return result is not None

def check_user_is_not_collaborator(user_id: int, channel_id: int, session: Session) -> bool:
    stmt = select(ChannelUser).join(Role).where(
        ChannelUser.user_id == user_id,
        ChannelUser.channel_id == channel_id,
        Role.name != RoleEnum.collaborator
    )
    result = session.exec(stmt).first()
    return result is not None


def validate_user_is_channel_manager(user_id: int, channel_id: int, session: Session) -> None:
    """
    Validate that a user is a channel manager for a specific channel, raise exception if not.
    
    Args:
        user_id: The ID of the user
        channel_id: The ID of the channel
        session: Database session
        
    Raises:
        HTTPException: If user is not a channel manager for the channel
    """
    if not check_user_is_channel_manager(user_id, channel_id, session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only channel managers can perform this action"
        )


def validate_user_is_not_collaborator(user_id: int, channel_id: int, session: Session) -> None:

    if not check_user_is_not_collaborator(user_id, channel_id, session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Collaborators can't perform this action"
        )

def check_user_channel_access(user_id: int, channel_id: int, session: Session) -> bool:
    """
    Check if a user has access to a specific channel.
    
    Args:
        user_id: The ID of the user
        channel_id: The ID of the channel
        session: Database session
        
    Returns:
        bool: True if user has access, False otherwise
    """
    statement = select(ChannelUser).where(
        ChannelUser.user_id == user_id,
        ChannelUser.channel_id == channel_id
    )
    result = session.exec(statement).first()
    return result is not None


def validate_user_channel_access(user_id: int, channel_id: int, session: Session) -> None:
    """
    Validate that a user has access to a channel, raise exception if not.
    
    Args:
        user_id: The ID of the user
        channel_id: The ID of the channel
        session: Database session
        
    Raises:
        HTTPException: If user doesn't have access to the channel
    """
    if not check_user_channel_access(user_id, channel_id, session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User does not have access to this channel"
        )