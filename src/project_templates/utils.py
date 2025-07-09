from sqlmodel import Session, select
from fastapi import HTTPException, status
from src.project_templates.models import TemplateTask, ProjectTemplate
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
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


def validate_channel_exists(channel_id: int, session: Session) -> WorkspaceChannel:
    """
    Validate that a channel exists and return it.
    
    Args:
        channel_id: The ID of the channel
        session: Database session
        
    Returns:
        WorkspaceChannel: The channel object if it exists
        
    Raises:
        HTTPException: If channel does not exist
    """
    channel = session.get(WorkspaceChannel, channel_id)
    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found"
        )
    return channel


def create_project_template_with_tasks(
    template_data: dict,
    task_names: list[str],
    user_id: int,
    session: Session
) -> ProjectTemplate:
    """
    Create a project template with its associated tasks.
    
    Args:
        template_data: Dictionary containing template information
        task_names: List of task names to create
        user_id: ID of the user creating the template
        session: Database session
        
    Returns:
        ProjectTemplate: The created template with tasks
    """
    # Create the template
    template = ProjectTemplate(
        name=template_data["name"],
        channel_id=template_data.get("channel_id"),
        created_by=user_id
    )
    
    session.add(template)
    session.flush()
    session.refresh(template)
    
    # Create the tasks in order
    for order_index, task_name in enumerate(task_names):
        template_task = TemplateTask(
            name=task_name.strip(),
            template_id=template.id
        )
        session.add(template_task)
    
    session.commit()
    session.refresh(template)
    
    return template


def get_accessible_project_templates(user_id: int, session: Session) -> list[ProjectTemplate]:
    """
    Get all project templates that a user has access to.
    
    A user has access to a project template if:
    - They are a channel manager of the channel that the template belongs to
    - The template has no channel_id (global template)
    
    Args:
        user_id: The ID of the user
        session: Database session
        
    Returns:
        List of ProjectTemplate objects the user has access to
    """
    # Get all channels where the user is a channel manager
    channel_manager_statement = select(ChannelUser.channel_id).join(Role).where(
        ChannelUser.user_id == user_id,
        Role.name == RoleEnum.channel_manager
    )
    managed_channel_ids = session.exec(channel_manager_statement).all()
    
    # Get templates where:
    # 1. channel_id is None (global templates)
    # 2. channel_id is in the list of channels the user manages
    template_statement = select(ProjectTemplate).where(
        (ProjectTemplate.channel_id.is_(None)) | 
        (ProjectTemplate.channel_id.in_(managed_channel_ids))
    )
    
    return session.exec(template_statement).all()