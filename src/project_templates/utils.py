from sqlmodel import Session, select
from fastapi import HTTPException, status
from src.project_templates.models import TemplateTask
from src.workspaceChannels.models import ChannelUser
from src.roles.models import Role, RoleEnum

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
    

def get_project_template_tasks(project_template_id: int, session: Session):
    """
    Get all tasks for a specific project template.
    
    Args:
        project_template_id: The ID of the project template
        session: Database session
        
    Returns:
        List of tasks associated with the project template
    """
    statement = select(TemplateTask).where(TemplateTask.template_id == project_template_id)
    return session.exec(statement).all()