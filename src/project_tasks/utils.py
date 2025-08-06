import logging
import os
from datetime import date, datetime, timezone
from typing import List, Optional

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError, NoCredentialsError
from fastapi import HTTPException
from sqlmodel import Session, select

from src.ideas.models import Idea
from src.project_tasks.models import (FreestyleTaskCreate, LinkRequest,
                                      ProjectTask, ProjectTaskExternalLink,
                                      TaskStatus, TaskStatusEnum)
from src.projects.models import Project, ProjectPublic
from src.roles.models import Role, RoleEnum
from src.template_tasks.models import TemplateTask
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel


def assign_tasks_to_project_from_template(
    project_id: int,
    template_id: int,
    session: Session,
    created_by: Optional[int] = None,
    priority_id: Optional[int] = 1,
    status_id: Optional[int] = 1,
) -> None:
    """
    Assigns all template_tasks from the given template to the project as project_tasks.

    Args:
        project_id (int): ID of the target project.
        template_id (int): ID of the template from which to copy tasks.
        session (Session): Active database session.
        created_by (Optional[int], optional): ID of the user who creates the tasks. Default None.
        priority_id (int, optional): Default priority ID. Default 1.
        status_id (int, optional): Default status ID. Default 1.
    """
    # Get template tasks
    template_tasks = session.exec(
        select(TemplateTask).where(TemplateTask.template_id == template_id)
    ).all()

    in_progress = False

    # Create a project_task for each template_task
    for template_task in template_tasks:
        project_task = ProjectTask(
            project_id=project_id,
            template_task_id=template_task.id,
            is_from_template=True,
            name=template_task.name,
            priority_id=priority_id,
            status_id=status_id,
            created_by=created_by,
            created_at=datetime.now(timezone.utc),
            assignee_id=template_task.default_collaborator_id if template_task.auto_assign else None,
            order=template_task.order
        )
        session.add(project_task)

        if not in_progress and template_task.default_collaborator_id:
            from src.projects.utils import set_project_status_in_progress
            project = session.get(Project, project_id)
            set_project_status_in_progress(project, session)
            in_progress = True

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


def verify_user_has_task_access(user_id: int, task: ProjectTask, project: Project, session: Session) -> bool:
    """
    Verify if a user has access to a task (either as assignee or channel manager).
    
    Args:
        user_id: The ID of the user to verify
        task: The ProjectTask instance
        project: The Project instance
        session: Database session
        
    Returns:
        bool: True if user has access, False otherwise
    """
    # Check if user is the assignee
    is_assignee = task.assignee_id == user_id
    
    # Check if user is a channel manager
    is_manager = False
    try:
        validate_user_is_channel_manager(user_id, project.channel_id, session)
        is_manager = True
    except:
        pass
    
    return is_assignee or is_manager


def get_user_assigned_tasks(
    user_id: int,
    session: Session,
    channel_name: Optional[str] = None,
    project_name: Optional[str] = None,
    task_name: Optional[str] = None,
    deadline: Optional[date] = None,
    status_id: Optional[int] = None,
    priority_id: Optional[int] = None
) -> List[dict]:
    """
    Get all tasks assigned to a specific user with project and channel details, with optional filters.
    
    Args:
        user_id: The ID of the user to get tasks for
        session: Database session
        channel_name: Optional filter by channel name (partial match)
        project_name: Optional filter by project name (partial match)
        task_name: Optional filter by task name (partial match)
        deadline: Optional filter by specific deadline date
        status_id: Optional filter by task status ID
        priority_id: Optional filter by task priority ID
        
    Returns:
        List[dict]: List of filtered tasks with channel, project and task details
    """
    
    query = select(ProjectTask).where(ProjectTask.assignee_id == user_id)
    
    if task_name:
        query = query.where(ProjectTask.name.ilike(f"%{task_name}%"))
    
    if deadline:
        query = query.where(ProjectTask.deadline == deadline)
    
    if status_id:
        query = query.where(ProjectTask.status_id == status_id)
    
    if priority_id:
        query = query.where(ProjectTask.priority_id == priority_id)

    user_tasks = session.exec(query).all()

    tasks_with_details = []
    
    for task in user_tasks:
        # Get project details
        project = session.get(Project, task.project_id)
        if not project:
            continue
            
        # Get channel details
        channel = session.get(WorkspaceChannel, project.channel_id)
        if not channel:
            continue
            
        # Apply channel_name filter (case-insensitive partial match)
        if channel_name and channel_name.lower() not in channel.channel_name.lower():
            continue
            
        # Get idea details for project name
        idea = session.get(Idea, project.idea_id)
        idea_title = idea.title if idea else f"Project {project.id}"
        
        # Apply project_name filter (case-insensitive partial match)
        if project_name and project_name.lower() not in idea_title.lower():
            continue
        
        task_detail = {
            "channel_name": channel.channel_name,
            "channel_logo": channel.logo,
            "project_name": idea_title,
            "task": task
        }
        
        tasks_with_details.append(task_detail)
    
    return tasks_with_details


def upload_links_to_task(
    task_id: int,
    current_user_id: int,
    links: List[LinkRequest],
    session: Session,
    logger: logging.Logger
) -> None:
    """
    Upload external links to a project task.

    Args:
        task_id (int): ID of the project task to which links will be added.
        current_user_id (int): ID of the user uploading the links.
        links (List): List of external link objects with url and url_description attributes.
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
            session.flush()
            logger.debug(f"Successfully created external link record with id: {link_obj.id}")
        except Exception as e:
            logger.debug(f"Failed to save external link to database: {str(e)}", exc_info=True)
            raise RuntimeError(f"Failed to save external link: {str(e)}") from e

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



def get_s3_client():
    """
    Get S3 client instance with Signature V4 enabled.
    
    Returns:
        boto3.client: S3 client instance
        
    Raises:
        HTTPException: If AWS credentials are not configured
    """
    try:
        return boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION'),
            config=Config(signature_version='s3v4') 
        )
    except NoCredentialsError:
        raise HTTPException(
            status_code=500,
            detail="AWS credentials not configured"
        )


def generate_presigned_upload_url(
    bucket_name: str,
    object_key: str,
    expiration: int = 1800,  # 30 minutes
    max_file_size: int = 10 * 1024 * 1024  # 10MB
) -> dict:
    """
    Generate a presigned URL for uploading files to S3.
    
    Args:
        bucket_name: S3 bucket name
        object_key: S3 object key (file path)
        expiration: URL expiration time in seconds (default: 30 minutes)
        max_file_size: Maximum file size in bytes (default: 10MB)
        
    Returns:
        dict: Presigned URL and fields for upload
        
    Raises:
        HTTPException: If presigned URL generation fails
    """
    try:
        s3_client = get_s3_client()
        
        conditions = [
            ["content-length-range", 1, max_file_size]
        ]
        
        presigned_post = s3_client.generate_presigned_post(
            Bucket=bucket_name,
            Key=object_key,
            Fields=None,
            Conditions=conditions,
            ExpiresIn=expiration
        )
        
        return {
            "url": presigned_post["url"],
            "fields": presigned_post["fields"],
            "max_file_size": max_file_size,
            "expires_in": expiration
        }
        
    except ClientError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate upload URL: {str(e)}"
        )


def generate_presigned_download_url(
    bucket_name: str,
    object_key: str,
    expiration: int = 1800  # 30 minutes
) -> str:
    """
    Generate a presigned URL for downloading files from S3.
    
    Args:
        bucket_name: S3 bucket name
        object_key: S3 object key (file path)
        expiration: URL expiration time in seconds (default: 30 minutes)
        
    Returns:
        str: Presigned download URL
        
    Raises:
        HTTPException: If presigned URL generation fails
    """
    try:
        s3_client = get_s3_client()
        
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket_name, 'Key': object_key},
            ExpiresIn=expiration
        )
        
        return presigned_url
        
    except ClientError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate download URL: {str(e)}"
        )


def validate_file_size(file_size: int, max_size: int = 10 * 1024 * 1024) -> None:
    """
    Validate file size against maximum allowed size.
    
    Args:
        file_size: Size of the file in bytes
        max_size: Maximum allowed size in bytes (default: 10MB)
        
    Raises:
        HTTPException: If file size exceeds maximum
    """
    if file_size > max_size:
        max_size_mb = max_size / (1024 * 1024)
        file_size_mb = file_size / (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"File size ({file_size_mb:.1f}MB) exceeds maximum allowed size ({max_size_mb:.1f}MB)"
        )


def generate_unique_s3_key(user_id: int, task_id: int, filename: str) -> str:
    """
    Generate a unique S3 key for file storage.
    
    Args:
        user_id: ID of the user uploading the file
        task_id: ID of the task the file belongs to
        filename: Original filename
        
    Returns:
        str: Unique S3 key
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    # Remove any path separators from filename for security
    safe_filename = filename.replace('/', '_').replace('\\', '_')
    return f"task-attachments/{task_id}/{user_id}_{timestamp}_{safe_filename}"


def build_task_with_details(task: ProjectTask, session: Session) -> dict:
    """
    Build a ProjectTaskWithDetails response by fetching related data.
    
    Args:
        task: The ProjectTask instance
        session: Database session
        
    Returns:
        dict: Task data with all related details
        
    Raises:
        HTTPException: If required related data is not found
    """
    from src.ideas.models import Idea
    from src.priorities.models import Priority
    from src.projects.models import Project
    from src.template_tasks.models import TemplateTask
    from src.users.models import User

    # Get project
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {task.project_id} not found")
    
    # Get idea for project title
    idea = session.get(Idea, project.idea_id) if project.idea_id else None
    project_title = idea.title if idea else f"Project {project.id}"
    
    # Get template task name if applicable
    template_task_name = None
    if task.template_task_id:
        template_task = session.get(TemplateTask, task.template_task_id)
        template_task_name = template_task.name if template_task else None
    
    # Get assignee name
    assignee_name = None
    if task.assignee_id:
        assignee = session.get(User, task.assignee_id)
        assignee_name = f"{assignee.name}" if assignee else None
    
    # Get creator name
    creator_name = None
    if task.created_by:
        creator = session.get(User, task.created_by)
        creator_name = f"{creator.first_name} {creator.last_name}" if creator else None
    
    # Get priority name
    priority = session.get(Priority, task.priority_id)
    if not priority:
        raise HTTPException(status_code=404, detail=f"Priority {task.priority_id} not found")
    
    # Get status name
    status_obj = session.get(TaskStatus, task.status_id)
    if not status_obj:
        raise HTTPException(status_code=404, detail=f"Status {task.status_id} not found")
    
    return {
        "id": task.id,
        "project_id": task.project_id,
        "template_task_id": task.template_task_id,
        "is_from_template": task.is_from_template,
        "name": task.name,
        "instruction": task.instruction,
        "assignee_id": task.assignee_id,
        "deadline": task.deadline,
        "priority_id": task.priority_id,
        "status_id": task.status_id,
        "created_by": task.created_by,
        "created_at": task.created_at,
        "project_title": project_title,
        "template_task_name": template_task_name,
        "assignee_name": assignee_name,
        "creator_name": creator_name,
        "priority_name": priority.name,
        "status_name": status_obj.name.value
    }


def create_freestyle_task(
    task_details: FreestyleTaskCreate,
    user_id: int,
    session: Session
) -> ProjectPublic:
    """
    Create a freestyle task for a project.
    
    Args:
        task_details: Details of the freestyle task to create
        user_id: The ID of the user creating the task
        session: Database session
        
    Returns:
        ProjectPublic: The created project containing the freestyle task
    """
    # Validate that the user has access to the channel
    validate_user_is_channel_manager(user_id, task_details.channel_id, session)
    
    # Create the idea directly without using the validation function to avoid separate commit
    idea = Idea(
        title=task_details.task_name,
        summary=task_details.instructions,
        priority_id=1,  # Default priority
        channel_id=task_details.channel_id,
        created_by=user_id
    )
    session.add(idea)
    session.flush()
    session.refresh(idea)

    # Create the project using the idea
    project = Project(
        idea_id=idea.id,
        channel_id=task_details.channel_id,
        created_by=user_id,
        publish_date=task_details.deadline
    )
    session.add(project)
    session.flush()
    session.refresh(project)

    # Create the freestyle task
    freestyle_task = ProjectTask(
        project_id=project.id,
        template_task_id=None,
        is_from_template=False,
        name=task_details.task_name,
        instruction=task_details.instructions,
        assignee_id=task_details.assignee_id,
        deadline=task_details.deadline,
        priority_id=1,  # Default priority
        status_id=1,    # Default status (not_started)
        created_by=user_id
    )

    session.add(freestyle_task)
    session.commit()
    session.refresh(freestyle_task)

    return ProjectPublic(
        id=project.id,
        idea_id=project.idea_id,
        channel_id=project.channel_id,
        created_by=project.created_by,
        status_id=project.status_id,
        template_id=project.template_id,
        created_at=project.created_at,
        publish_date=project.publish_date
    )