from datetime import datetime, timezone
from typing import List

from fastapi import HTTPException, status
from sqlmodel import Session, select

from sqlalchemy import cast, String

from src.project_tasks.models import ProjectTask
from src.project_templates.models import ProjectTemplate
from src.projects.models import Project
from src.roles.enums import RoleEnum
from src.roles.models import Role
from src.template_tasks.models import TemplateTask
from src.users.models import User
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel


def get_superiors_of_channel(channel_id: int, session: Session):
    
    allowed_roles = {
        RoleEnum.assistant_manager.value,
        RoleEnum.channel_manager.value
    }

    channel_users = session.exec(
        select(ChannelUser).join(Role).where(
            ChannelUser.channel_id == channel_id,
           Role.name.in_(allowed_roles)
        )
    ).all()

    return channel_users


def validate_collaborator_exists(
    user_id: int,
    channel_id: int,
    session: Session
) -> None:
    """
    Validate that a collaborator (user) exists.
    
    Args:
        user_id: The ID of the user
        session: Database session
        
    Raises:
        HTTPException: If user does not exist, is not part of channel, or doesn't have collaborator role
    """
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found"
        )
    
    allowed = {
        RoleEnum.collaborator.value,
        RoleEnum.channel_manager.value
    }
    
    # Check if user is part of the channel with collaborator role
    channel_user = session.exec(
        select(ChannelUser).join(Role).where(
            ChannelUser.user_id == user_id,
            ChannelUser.channel_id == channel_id,
            Role.name.in_(allowed)
        )
    ).first()
    
    if not channel_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User with ID {user_id} is not a collaborator in channel {channel_id}"
        )

def get_workspace_id_by_workspacechannel(
    channel_id: int,
    session: Session
) -> int:
    """
    Get the workspace_id for a given workspace channel ID.

    Args:
        channel_id: The ID of the workspace channel.
        session: The database session.

    Returns:
        The workspace_id.

    Raises:
        HTTPException: If the channel is not found.
    """
    statement = select(WorkspaceChannel).where(WorkspaceChannel.id == channel_id)
    channel = session.exec(statement).first()

    if not channel:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Channel not found")

    return channel.workspace_id


def create_default_project_template(channel_id: int, created_by: int, session: Session) -> None:
    """
    Create the default project template (Default Template) for a new channel.
    
    Args:
        channel_id: The ID of the channel to create the template for
        created_by: The ID of the user creating the template
        session: Database session
    """
    # Create the project template
    template = ProjectTemplate(
        name="Default Template",
        channel_id=channel_id,
        created_by=created_by,
        created_at=datetime.now(timezone.utc)
    )
    
    session.add(template)
    session.flush()
    session.refresh(template)
    
    # Define the default tasks
    default_tasks = [
        "Write video script",
        "Write voiceover script", 
        "Voiceover recording",
        "Video editing",
        "Thumbnail design",
        "Upload and schedule"
    ]
    
    # Create template tasks
    for order, task_name in enumerate(default_tasks, 1):
        template_task = TemplateTask(
            template_id=template.id,
            name=task_name,
            order=order,
            default_collaborator_id=None,
            auto_assign=False
        )
        session.add(template_task)
    
    session.commit()


def unassign_user_tasks_from_channel(
    user_id: int,
    channel_id: int,
    session: Session
) -> List[int]:
    """
    Unassign all tasks assigned to a user in projects belonging to a specific channel.
    
    Args:
        user_id: The ID of the user to unassign tasks from
        channel_id: The ID of the channel 
        session: Database session
        
    Returns:
        List[int]: List of task IDs that were unassigned
        
    Raises:
        None
    """
    try:        
        # Find all tasks assigned to the user in projects belonging to this channel
        statement = (
            select(ProjectTask)
            .join(Project, ProjectTask.project_id == Project.id)
            .where(
                ProjectTask.assignee_id == user_id,
                Project.channel_id == channel_id
            )
        )
        
        user_tasks = session.exec(statement).all()
        unassigned_task_ids = []
        
        # Unassign the tasks by setting assignee_id to None
        for task in user_tasks:
            unassigned_task_ids.append(task.id)
            task.assignee_id = None
            session.add(task)
        
        if unassigned_task_ids:
            session.flush()
            
        return unassigned_task_ids
        
    except:
        return []