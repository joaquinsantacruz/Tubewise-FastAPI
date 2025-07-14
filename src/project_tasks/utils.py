import logging
from typing import Optional, List
from fastapi import HTTPException
from sqlmodel import Session, select
from datetime import datetime, timezone

from src.roles.models import Role, RoleEnum
from src.template_tasks.models import TemplateTask
from src.project_tasks.models import ProjectTask, ProjectTaskExternalLink, TaskStatus, TaskStatusEnum
from src.workspaceChannels.models import ChannelUser
from src.projects.models import Project
from src.workspaceChannels.models import WorkspaceChannel
from src.ideas.models import Idea

def assign_tasks_to_project_from_template(
    project_id: int,
    template_id: int,
    session: Session,
    created_by: Optional[int] = None,
    default_priority_id: int = 1,
    default_status_id: int = 1,
) -> None:
    """
    Assigns all template_tasks from the given template to the project as project_tasks.

    Args:
        project_id (int): ID of the target project.
        template_id (int): ID of the template from which to copy tasks.
        session (Session): Active database session.
        created_by (Optional[int], optional): ID of the user who creates the tasks. Default None.
        default_priority_id (int, optional): Default priority ID. Default 1.
        default_status_id (int, optional): Default status ID. Default 1.
    """
    # Get template tasks
    template_tasks = session.exec(
        select(TemplateTask).where(TemplateTask.template_id == template_id)
    ).all()

    # Create a project_task for each template_task
    for template_task in template_tasks:
        project_task = ProjectTask(
            project_id=project_id,
            template_task_id=template_task.id,
            is_from_template=True,
            name=template_task.name,
            priority_id=default_priority_id,
            status_id=default_status_id,
            created_by=created_by,
            created_at=datetime.now(timezone.utc),
        )
        session.add(project_task)

    session.flush()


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
    statement = select(ChannelUser).join(Role).where(
        ChannelUser.user_id == user_id,
        ChannelUser.channel_id == channel_id,
        Role.name == RoleEnum.channel_manager
    )
    result = session.exec(statement).first()
    
    if not result:
        raise HTTPException(
            status_code=403,
            detail="Only channel managers can perform this action"
        )


def get_user_assigned_tasks(
    user_id: int,
    session: Session
) -> List[dict]:
    """
    Get all tasks assigned to a specific user with project and channel details.
    
    Args:
        user_id: The ID of the user to get tasks for
        session: Database session
        
    Returns:
        List[dict]: List of tasks with channel, project and task details
    """
    
    # Get all tasks assigned to the user with related data
    statement = select(ProjectTask).where(ProjectTask.assignee_id == user_id)
    user_tasks = session.exec(statement).all()
    
    tasks_with_details = []
    
    for task in user_tasks:
        # Get project details
        project = session.get(Project, task.project_id)
        if not project:
            raise HTTPException(
                status_code=404,
                detail=f"Project with ID {task.project_id} not found"
            )
            
        # Get channel details
        channel = session.get(WorkspaceChannel, project.channel_id)
        if not channel:
            raise HTTPException(
                status_code=404,
                detail=f"Channel with ID {project.channel_id} not found"
            )
            
        # Get idea details for project name
        idea = session.get(Idea, project.idea_id)
        project_name = idea.title if idea else f"Project {project.id}"
        
        task_detail = {
            "channel_name": channel.channel_name,
            "channel_logo": channel.logo,
            "project_name": project_name,
            "task": task
        }
        
        tasks_with_details.append(task_detail)
    
    return tasks_with_details


def upload_links_to_task(
    task_id: int,
    current_user_id: int,
    links: List[str],
    session: Session,
    logger: logging.Logger
) -> None:
    """
    Upload external links to a project task.

    Args:
        task_id (int): ID of the project task to which links will be added.
        current_user_id (int): ID of the user uploading the links.
        links (List[str]): List of external links to upload.
        session (Session): Active database session.
        logger (logging.Logger): Logger instance for logging messages.
    
    Raises:
        RuntimeError: If saving the link to the database fails.
    """
    for link in links:
        try:
            link_obj = ProjectTaskExternalLink(
                task_id=task_id,
                url=link.url,
                url_description=link.url_description,
                uploaded_by=current_user_id
            )
            session.add(link_obj)

            session.refresh(link_obj)
            logger.debug(f"Successfully created external link record with id: {link_obj.id}")
        except Exception as e:
            logger.debug(f"Failed to save external link to database: {str(e)}", exc_info=True)
            raise RuntimeError("Failed to save external link") from e

def mark_task_as_submitted(
    task: ProjectTask,
    session: Session,
    logger: logging.Logger
) -> None:
    """
    Mark a task as submitted by updating its status_id.
    
    Raises:
        ValueError: if status 'submitted' does not exist.
        RuntimeError: if updating the task status fails.
    """
    try:
        submitted_status = session.exec(
            select(TaskStatus).where(TaskStatus.name == TaskStatusEnum.submitted)
        ).first()
        
        if not submitted_status:
            raise ValueError("'submitted' status not found")
        
        task.status_id = submitted_status.id
        session.add(task)
        logger.debug(f"Successfully marked task {task.id} as submitted")
    except Exception as e:
        logger.debug(f"Failed to mark task as submitted: {str(e)}", exc_info=True)
        raise RuntimeError(f"Failed to update task status: {str(e)}") from e