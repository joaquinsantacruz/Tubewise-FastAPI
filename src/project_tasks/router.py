import os
import boto3
from uuid import uuid4
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlmodel import Session, select
from dotenv import load_dotenv

from src.project_tasks.utils import validate_user_is_channel_manager
from src.db import get_session
from src.auth.utils import get_current_user
from src.project_tasks.models import ProjectTask, ProjectTaskAttachment, ProjectTaskAttachmentPublic, ProjectTaskPublic, TaskStatusEnum, TaskStatus
from src.projects.models import Project
from src.users.models import User
from src.workspaceChannels.models import ChannelUser
# import logging

# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)
from src.logging_config import get_logger
logger = get_logger(__name__)

load_dotenv()
router = APIRouter()


@router.put("/{task_id}/assign-collaborator", response_model=ProjectTaskPublic, status_code=status.HTTP_200_OK)
def assign_collaborator_to_task(
    task_id: int,
    assignee_id: int,
    instruction: str = None,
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


@router.post("/{task_id}/attachments", response_model=ProjectTaskAttachmentPublic, status_code=status.HTTP_201_CREATED)
def upload_task_attachment(
    task_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    logger.debug(f"Starting upload attachment for task_id: {task_id}, user_id: {current_user.id}")
    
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

    logger.debug(f"File details - name: {file.filename}, content_type: {file.content_type}, size: {file.size if hasattr(file, 'size') else 'unknown'}")

    file_ext = file.filename.split(".")[-1]
    s3_key = f"task_{task_id}/{uuid4()}.{file_ext}"
    bucket_name = os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME")

    logger.debug(f"Uploading to S3 - bucket: {bucket_name}, key: {s3_key}")

    try:
        s3_client.upload_fileobj(file.file, bucket_name, s3_key)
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
        session.commit()
        session.refresh(attachment)
        logger.debug(f"Successfully created attachment record with id: {attachment.id}")
        return attachment
    except Exception as e:
        logger.debug(f"Failed to save attachment to database: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to save attachment: {str(e)}")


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


@router.get("/{task_id}/attachments", response_model=list[ProjectTaskAttachmentPublic], status_code=status.HTTP_200_OK)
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

    attachments = session.exec(
        select(ProjectTaskAttachment).where(ProjectTaskAttachment.task_id == task_id)
    ).all()

    return attachments 