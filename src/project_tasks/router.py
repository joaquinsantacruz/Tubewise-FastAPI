import os
import boto3
from uuid import uuid4
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session, select
from dotenv import load_dotenv

from src.project_tasks.utils import validate_user_is_channel_manager
from src.db import get_session
from src.auth.utils import get_current_user
from src.project_tasks.models import ProjectTask, ProjectTaskAttachment, ProjectTaskAttachmentPublic, ProjectTaskPublic, TaskStatusEnum, TaskStatus
from src.projects.models import Project
from src.users.models import User
from src.workspaceChannels.models import ChannelUser

load_dotenv()
router = APIRouter()


@router.put("/{task_id}/assign-collaborator", status_code=200, response_model=ProjectTaskPublic)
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

@router.post("/{task_id}/attachments", status_code=201)
def upload_task_attachment(
    task_id: int,
    file: UploadFile = File(...),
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
        raise HTTPException(status_code=403, detail="Not authorized to upload an attachment")

    file_ext = file.filename.split(".")[-1]
    s3_key = f"task_{task_id}/{uuid4()}.{file_ext}"

    try:
        s3_client.upload_fileobj(file.file, os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME"), s3_key)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file to S3: {str(e)}")

    s3_url = f"https://{os.getenv('S3_TASK_ATTACHMENTS_BUCKET_NAME')}.s3.amazonaws.com/{s3_key}"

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
    return attachment


@router.delete("/{task_id}/attachments/{attachment_id}", status_code=204)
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


@router.get("/{task_id}/attachments", response_model=list[ProjectTaskAttachmentPublic])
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