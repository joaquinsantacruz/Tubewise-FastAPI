from sqlmodel import Session, select
from fastapi import HTTPException, status
from src.project_templates.models import TemplateTask, ProjectTemplate
from src.projects.models import Project
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
from src.roles.models import Role, RoleEnum
from src.users.models import User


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
    Get all tasks for a specific project template, ordered by order field.
    
    Args:
        project_template_id: The ID of the project template
        session: Database session
        
    Returns:
        List of tasks associated with the project template, ordered by order field
    """
    statement = select(TemplateTask).where(
        TemplateTask.template_id == project_template_id
    ).order_by(TemplateTask.order)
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
    tasks_data: list,
    user_id: int,
    session: Session
) -> ProjectTemplate:
    """
    Create a project template with its associated tasks.
    
    Args:
        template_data: Dictionary containing template information
        tasks_data: List of task data with name, order, collaborator info
        user_id: ID of the user creating the template
        session: Database session
        
    Returns:
        ProjectTemplate: The created template with tasks
    """
    # Validate task orders
    validate_task_orders(tasks_data)
    
    # Validate collaborators exist
    for task_data in tasks_data:
        if task_data.get("default_collaborator_id"):
            validate_collaborator_exists(task_data["default_collaborator_id"], template_data.get("channel_id"), session)
    
    # Create the template
    template = ProjectTemplate(
        name=template_data["name"],
        channel_id=template_data.get("channel_id"),
        created_by=user_id
    )
    
    session.add(template)
    session.flush()
    session.refresh(template)
    
    # Create the tasks with all their properties
    for task_data in tasks_data:
        template_task = TemplateTask(
            name=task_data["name"].strip(),
            template_id=template.id,
            default_collaborator_id=task_data.get("default_collaborator_id"),
            auto_assign=task_data.get("auto_assign", False),
            order=task_data["order"]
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


def delete_project_template_with_tasks(
    template_id: int,
    user_id: int,
    session: Session
) -> None:
    """
    Delete a project template and all its associated tasks.
    
    Args:
        template_id: ID of the template to delete
        user_id: ID of the user deleting the template
        session: Database session
        
    Raises:
        HTTPException: If template not found, user lacks permissions, or template is global
    """
    # Prevent deletion of global template
    if template_id == 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Global project template cannot be deleted"
        )
    
    # Get the template
    template = session.get(ProjectTemplate, template_id)
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project template not found"
        )
    
    # Validate permissions
    if template.channel_id:
        validate_user_is_channel_manager(user_id, template.channel_id, session)
    
    # Check if template is being used by any projects
    projects_using_template = session.exec(
        select(Project).where(Project.template_id == template_id)
    ).all()
    
    if projects_using_template:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot delete template. It is being used by {len(projects_using_template)} project(s)"
        )
    
    # Delete all associated template tasks first (due to foreign key constraints)
    template_tasks = session.exec(
        select(TemplateTask).where(TemplateTask.template_id == template_id)
    ).all()
    
    for task in template_tasks:
        session.delete(task)
    
    # Delete the template
    session.delete(template)
    session.commit()


def validate_collaborator_exists(
        user_id: int,
        channel_id: int,
        session: Session) -> None:
    """
    Validate that a collaborator (user) exists.
    
    Args:
        user_id: The ID of the user
        session: Database session
        
    Raises:
        HTTPException: If user does not exist
    """
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found"
        )
    
    channel_user = session.exec(
        select(ChannelUser).where(
            ChannelUser.user_id == user_id,
            ChannelUser.channel_id == channel_id
        )
    ).first()
    
    if not channel_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} is not part of channel {channel_id}"
        )