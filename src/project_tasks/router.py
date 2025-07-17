from io import BytesIO
import json
import os
from typing import List, Optional
import boto3
from uuid import uuid4
from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, UploadFile, status, Query
from sqlmodel import Session, select
from dotenv import load_dotenv
from src.project_tasks.utils import mark_task_as_submitted, upload_links_to_task, validate_user_is_channel_manager, get_user_assigned_tasks
from src.db import get_session
from src.auth.utils import get_current_user
from src.project_tasks.models import (
    ProjectTask, ProjectTaskAttachment, ProjectTaskExternalLink,
    ProjectTaskPublic, ProjectTaskWithDetails, TaskStatusEnum, TaskStatus, ProjectTaskUpdate,
    MyTaskResponse, TaskAttachmentsAndLinksResponse
)
from src.ideas.models import Idea
from src.workspaceChannels.models import WorkspaceChannel
from src.projects.models import Project
from src.users.models import User
from src.workspaceChannels.models import ChannelUser
from src.logging_config import get_logger
logger = get_logger(__name__)

load_dotenv()
router = APIRouter()



@router.patch("/{task_id}", response_model=ProjectTaskPublic, status_code=status.HTTP_200_OK)
def update_project_task(
    task_id: int,
    task_update: ProjectTaskUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Update a project task. Only channel managers can update it.
    """
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Project task not found")
    
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check authorization - only channel managers can update tasks
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
    except HTTPException:
        raise HTTPException(status_code=403, detail="Only channel managers can update tasks")
    
    # If updating assignee_id, validate that the new assignee is a channel member and not the current user
    if task_update.assignee_id is not None:
         
        current_status = session.get(TaskStatus, task.status_id)
        if current_status.name not in [TaskStatusEnum.not_started, TaskStatusEnum.in_progress]:
            raise HTTPException(
                status_code=403,
                detail=f"Cannot reassign task because its current status is '{current_status.name}'. Only 'not_started' or 'in_progress' tasks can be reassigned."
            )
        # Validate that the new assignee is a channel member
        statement = select(ChannelUser).where(
            ChannelUser.user_id == task_update.assignee_id,
            ChannelUser.channel_id == project.channel_id
        )
        channel_member = session.exec(statement).first()
        if not channel_member:
            raise HTTPException(status_code=403, detail="Assignee must be a member of the project channel")
    
    # Update task with provided data
    update_data = task_update.model_dump(exclude_unset=True)
    task.sqlmodel_update(update_data)
    
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@router.put("/{task_id}/assign-collaborator", response_model=ProjectTaskPublic, status_code=status.HTTP_200_OK)
def assign_collaborator_to_task(
    task_id: int,
    assignee_id: int = Query(...),
    instruction: str = Query(None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):    
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Project task not found")
    
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    validate_user_is_channel_manager(current_user.id, project.channel_id, session)
    current_status = session.get(TaskStatus, task.status_id)
    if current_status.name not in [TaskStatusEnum.not_started, TaskStatusEnum.in_progress]:
        raise HTTPException(
            status_code=403,
            detail=f"Cannot reassign task because its status is '{current_status.name}'. Only 'not_started' or 'in_progress' tasks can be reassigned."
        )

    statement = select(ChannelUser).where(
        ChannelUser.user_id == assignee_id,
        ChannelUser.channel_id == project.channel_id
    )
    channel_member = session.exec(statement).first()
    if not channel_member:
        raise HTTPException(status_code=403, detail="Assignee must be a member of the project channel")

    in_progress_status = session.exec(
        select(TaskStatus).where(TaskStatus.name == TaskStatusEnum.in_progress)
    ).first()
    if not in_progress_status:
        raise HTTPException(status_code=500, detail="'in_progress' status not found")

    task.assignee_id = assignee_id
    task.instruction = instruction if instruction else task.instruction
    task.status_id = in_progress_status.id
    session.add(task)
    session.commit()
    session.refresh(task)

    return task


s3_client = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION"),
)


@router.post("/{task_id}/deliveries", status_code=status.HTTP_201_CREATED)
async def submit_task_delivery(
    task_id: int,
    files: List[UploadFile] = File(default=[]),
    links_json: str = Form(default="[]"),
    message: Optional[str] = Body(default=None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    logger.debug(f"Starting upload attachment for task_id: {task_id}, user_id: {current_user.id}")
    
    try:
        links = json.loads(links_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid links JSON")

    
    task = session.get(ProjectTask, task_id)
    if not task:
        logger.debug(f"Task not found: {task_id}")
        raise HTTPException(status_code=404, detail="Task not found")

    logger.debug(f"Task found: {task_id}, project_id: {task.project_id}")

    project = session.get(Project, task.project_id)
    if not project:
        logger.debug(f"Project not found: {task.project_id}")
        raise HTTPException(status_code=404, detail="Project not found")

    logger.debug(f"Project found: {project.id}, channel_id: {project.channel_id}")

    is_assignee = task.assignee_id == current_user.id
    is_manager = False
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
        is_manager = True
        logger.debug(f"User {current_user.id} - {current_user.email} is channel manager")
    except Exception as e:
        logger.debug(f"User {current_user.id} - {current_user.email} is not channel manager: {str(e)}")

    logger.debug(f"Authorization check - is_assignee: {is_assignee}, is_manager: {is_manager}")

    if not (is_manager or is_assignee):
        logger.debug(f"User {current_user.id} - {current_user.email} not authorized to upload attachment for task {task_id}")
        raise HTTPException(status_code=403, detail="Not authorized to upload an attachment")

    bucket_name = os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME")

    for file in files:
        logger.debug(f"File details - name: {file.filename}, content_type: {file.content_type}, size: {file.size if hasattr(file, 'size') else 'unknown'}")

        file_ext = file.filename.split(".")[-1]
        s3_key = f"task_{task_id}/{uuid4()}.{file_ext}"

        logger.debug(f"Uploading to S3 - bucket: {bucket_name}, key: {s3_key}")

        try:
            contents = await file.read()
            s3_client.upload_fileobj(BytesIO(contents), bucket_name, s3_key)
            logger.debug(f"Successfully uploaded file to S3: {s3_key}")
        except Exception as e:
            logger.debug(f"Failed to upload file to S3: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Failed to upload file to S3: {str(e)}")

        s3_url = f"https://{bucket_name}.s3.amazonaws.com/{s3_key}"
        logger.debug(f"Generated S3 URL: {s3_url}")

        try:
            attachment = ProjectTaskAttachment(
                task_id=task_id,
                file_url=s3_url,
                file_name=file.filename,
                file_type=file.content_type,
                uploaded_by=current_user.id,
            )
            session.add(attachment)
            session.flush()
            session.refresh(attachment)
            logger.debug(f"Successfully created attachment record with id: {attachment.id}")
        except Exception as e:
            logger.debug(f"Failed to save attachment to database: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Failed to save attachment: {str(e)}")
    
    try:
        upload_links_to_task(
            task_id=task_id,
            current_user_id=current_user.id,
            links=links,
            session=session,
            logger=logger
        )
        logger.debug(f"Successfully uploaded {len(links)} links to task {task_id}")
    except Exception as e:
        logger.debug(f"Failed to upload links to task: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to upload links: {str(e)}")

    try:
        mark_task_as_submitted(task, session, logger)
        logger.debug(f"Successfully marked task {task_id} as submitted")
    except Exception as e:
        logger.debug(f"Failed to mark task as submitted: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to mark task as submitted: {str(e)}")

    session.commit()
    logger.debug(f"Successfully committed all attachments, links, and status update for task {task_id}")

    return {
        "uploaded_files": len(files),
        "uploaded_links": len(links),
        "status_updated": "submitted"
    }



@router.delete("/{task_id}/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_attachment(
    task_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    is_assignee = task.assignee_id == current_user.id
    is_manager = False
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
        is_manager = True
    except:
        pass

    if not (is_manager or is_assignee):
        raise HTTPException(status_code=403, detail="Not authorized to delete this attachment")

    attachment = session.get(ProjectTaskAttachment, attachment_id)
    if not attachment or attachment.task_id != task_id:
        raise HTTPException(status_code=404, detail="Attachment not found")

    s3_key = "/".join(attachment.file_url.split("/")[3:])
    try:
        s3_client.delete_object(Bucket=os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME"), Key=s3_key)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete file from S3: {str(e)}")

    session.delete(attachment)
    session.commit()
    
    
@router.get("/my-tasks", response_model=list[MyTaskResponse], status_code=status.HTTP_200_OK)
def get_tasks_by_collaborator(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all tasks assigned to the current user with project and channel details.
    """
    tasks_with_details = get_user_assigned_tasks(current_user.id, session)
    
    response_tasks = []
    for task_detail in tasks_with_details:
        response_task = MyTaskResponse(
            channel_name=task_detail["channel_name"],
            channel_logo=task_detail["channel_logo"],
            project_name=task_detail["project_name"],
            task=task_detail["task"]
        )
        response_tasks.append(response_task)
    
    return response_tasks


@router.get("/{task_id}/attachments", response_model=TaskAttachmentsAndLinksResponse, status_code=status.HTTP_200_OK)
def list_task_attachments(
    task_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    is_assignee = task.assignee_id == current_user.id
    is_manager = False
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
        is_manager = True
    except:
        pass

    if not (is_manager or is_assignee):
        raise HTTPException(status_code=403, detail="Not authorized to list this task's attachments")

    # Get attachments
    attachments = session.exec(
        select(ProjectTaskAttachment).where(ProjectTaskAttachment.task_id == task_id)
    ).all()

    # Get external links
    external_links = session.exec(
        select(ProjectTaskExternalLink).where(ProjectTaskExternalLink.task_id == task_id)
    ).all()

    user = session.get(User, task.assignee_id)

    return TaskAttachmentsAndLinksResponse(
        user=user,
        attachments=attachments,
        external_links=external_links
    ) 


@router.get("/{task_id}", response_model=MyTaskResponse, status_code=status.HTTP_200_OK)
def get_task_by_id(
    task_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    task = session.get(ProjectTask, task_id)
    if not task: 
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.get(Project, task.project_id)
    
    if not project:
            raise HTTPException(
                status_code=404,
                detail=f"Project with ID {task.project_id} not found"
            )
            
    channel = session.get(WorkspaceChannel, project.channel_id)
    
    if not channel:
            raise HTTPException(
                status_code=404,
                detail=f"Channel with ID {project.channel_id} not found"
            )
    
    idea = session.get(Idea, project.idea_id)
    project_name = idea.title if idea else f"Project {project.id}"
    
    task_detail = {
            "channel_name": channel.channel_name,
            "channel_logo": channel.logo,
            "project_name": project_name,
            "task": task
        }
    
    # Verify that the user is part of the channel that owns the task
    
    
    return task_detail


@router.patch("/{task_id}/request-modification", response_model=ProjectTaskPublic, status_code=status.HTTP_200_OK)
def request_task_modification(
    task_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Request modification for a task. Only channel managers can request modification.
    """
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if the user is a channel manager
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only channel managers can request modification"
        )
    
    # Update the task status to 'requested_modification'
    requested_modification_status = session.exec(
        select(TaskStatus).where(TaskStatus.name == TaskStatusEnum.requested_modification)
    ).first()
    
    if not requested_modification_status:
        raise HTTPException(status_code=500, detail="'requested_modification' status not found")
    
    task.status_id = requested_modification_status.id
    session.add(task)
    session.commit()
    session.refresh(task)

    return task


@router.patch("/{task_id}/approve-delivery", response_model=ProjectTaskPublic, status_code=status.HTTP_200_OK)
def approve_task_delivery(
    task_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Approve a task delivery. Only channel managers can approve deliveries.
    """
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if the user is a channel manager
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only channel managers can approve deliveries"
        )
    
    # Update the task status to 'approved'
    requested_modification_status = session.exec(
        select(TaskStatus).where(TaskStatus.name == TaskStatusEnum.approved)
    ).first()
    
    if not requested_modification_status:
        raise HTTPException(status_code=500, detail="'approved' status not found")
    
    task.status_id = requested_modification_status.id
    session.add(task)
    session.commit()
    session.refresh(task)

    return task