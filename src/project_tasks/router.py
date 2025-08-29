import os
from datetime import date
from typing import Optional

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, select

from src.auth.utils import get_current_user
from src.db import get_session
from src.ideas.models import Idea
from src.logging_config import get_logger
from src.middleware.permissions import validate_user_is_channel_manager
from src.notifications.service import create_notification
from src.project_tasks.enums import TaskStatusEnum
from src.project_tasks.models import (ProjectTask, ProjectTaskAttachment,
                                      ProjectTaskExternalLink, TaskStatus, RequestModificationPayload)
from src.project_tasks.schemas import (AttachmentConfirmRequest,
                                       AttachmentDownloadResponse,
                                       AttachmentPreviewResponse,
                                       FileUploadUrlResponse, MyTaskResponse,
                                       ProjectTaskAttachmentWithPresignedUrl,
                                       ProjectTaskPublic, ProjectTaskUpdate,
                                       ProjectTaskWithDetails,
                                       TaskAttachmentsAndLinksResponse,
                                       TaskDeliveryRequest,
                                       TaskDeliveryResponse)
from src.project_tasks.utils import (build_task_with_details,
                                     generate_presigned_download_url,
                                     generate_presigned_upload_url,
                                     generate_unique_s3_key, get_s3_client,
                                     get_user_assigned_tasks,
                                     mark_task_as_submitted,
                                     upload_links_to_task, validate_file_size,
                                     verify_user_has_task_access)
from src.projects.models import Project
from src.projects.utils import (set_project_status_completed,
                                set_project_status_in_progress)
from src.users.models import User
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
from src.deliveryMessages.utils import create_delivery_message, create_request_modification_message, get_last_delivery_message, get_last_req_mod_message
from src.deliveryMessages.models import DeliveryMessage

logger = get_logger(__name__)

load_dotenv()
router = APIRouter()

PREVIEW_URL_EXPIRATION_SECONDS = 3600
DOWNLOAD_URL_EXPIRATION_SECONDS = 1800

@router.patch("/{task_id}", response_model=ProjectTaskPublic, status_code=status.HTTP_200_OK)
async def update_project_task(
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
    # Send notification if assignee or status changed
    if task_update.assignee_id is not None:
        await create_notification(
            session,
            user_id=task_update.assignee_id,
            type="task_assigned",
            actor_id=current_user.id,
            object_type="task",
            object_id=task.id,
            data={"message": f"You have been assigned to task '{task.name}' by {current_user.name}"}
        )
    if task_update.status_id is not None:
        await create_notification(
            session,
            user_id=task.assignee_id,
            type="task_status_updated",
            actor_id=current_user.id,
            object_type="task",
            object_id=task.id,
            data={"message": f"Status of task '{task.name}' updated by {current_user.name}"}
        )
    return task


@router.put("/{task_id}/assign-collaborator", response_model=ProjectTaskPublic, status_code=status.HTTP_200_OK)
async def assign_collaborator_to_task(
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
    session.flush()
    session.refresh(task)

    set_project_status_in_progress(project, session)

    # Send notification to new assignee
    await create_notification(
        session,
        user_id=assignee_id,
        type="task_assigned",
        actor_id=current_user.id,
        object_type="task",
        object_id=task.id,
        data={"message": f"You have been assigned to task '{task.name}' by {current_user.name}"}
    )

    return task


@router.post("/{task_id}/deliveries", response_model=TaskDeliveryResponse, status_code=status.HTTP_201_CREATED)
async def submit_task_delivery(
    task_id: int,
    delivery_request: TaskDeliveryRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    Unified endpoint for task delivery preparation.
    - Creates DeliveryMessage entry
    - Generates presigned URLs for multiple files
    - Saves external links immediately
    - Does NOT mark task as submitted (use separate endpoint for that)
    """
    logger.debug(f"Starting task delivery preparation for task_id: {task_id}, user_id: {current_user.id}")
    
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Authorization check
    is_assignee = task.assignee_id == current_user.id
    is_manager = False
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
        is_manager = True
    except Exception:
        pass

    if not (is_manager or is_assignee):
        raise HTTPException(status_code=403, detail="Not authorized to work on this task")

    # 1. Crear el DeliveryMessage
    delivery_msg = create_delivery_message(
        session=session,
        task_id=task_id,
        user_id=current_user.id,
        message=delivery_request.message,
    )

    # 2. Generar presigned URLs para los files
    files_upload_urls = []
    bucket_name = os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME")
    
    if delivery_request.files:
        if not bucket_name:
            raise HTTPException(status_code=500, detail="S3 bucket not configured")
            
        for file_request in delivery_request.files:
            validate_file_size(file_request.file_size)
            
            # Generar unique S3 key
            s3_key = generate_unique_s3_key(current_user.id, task_id, file_request.file_name)
            
            # Presigned URL
            upload_data = generate_presigned_upload_url(
                bucket_name=bucket_name,
                object_key=s3_key,
                max_file_size=file_request.file_size
            )
            
            files_upload_urls.append(FileUploadUrlResponse(
                file_name=file_request.file_name,
                upload_url=upload_data["url"],
                upload_fields=upload_data["fields"],
                s3_key=s3_key,
                max_file_size=upload_data["max_file_size"],
                expires_in=upload_data["expires_in"],
                delivery_message_id=delivery_msg.id  
            ))
    
    # 3. Guardar links directamente
    links_saved = 0
    if delivery_request.links:        
        try:
            upload_links_to_task(
                task_id=task_id,
                current_user_id=current_user.id,
                links=delivery_request.links,
                session=session,
                logger=logger,
                delivery_message_id=delivery_msg.id   
            )
            links_saved = len(delivery_request.links)
        except Exception as e:
            logger.error(f"Failed to save links: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Failed to save links: {str(e)}")

    session.commit()

    # 4. Chequear si el task ya tiene entregables
    existing_attachments = len(session.exec(
        select(ProjectTaskAttachment).where(ProjectTaskAttachment.task_id == task_id)
    ).all())
    
    total_files = existing_attachments + len(files_upload_urls)
    total_deliverables = total_files + links_saved
    task_ready = total_deliverables > 0

    next_steps = []
    if files_upload_urls:
        next_steps.append(f"Upload {len(files_upload_urls)} files using the provided URLs")
        next_steps.append("Confirm each upload using the /attachments/confirm endpoint")
    if task_ready:
        next_steps.append("Submit the task using the /submit endpoint")
    else:
        next_steps.append("Add at least one file or link before submitting")

    return TaskDeliveryResponse(
        files_upload_urls=files_upload_urls,
        links_saved=links_saved,
        message=f"Delivery preparation completed. Generated {len(files_upload_urls)} upload URLs, saved {links_saved} links.",
        next_steps=", ".join(next_steps),
        task_ready_for_submission=task_ready,
        delivery_message_id=delivery_msg.id,
        delivery_text=delivery_msg.message,
        created_at=delivery_msg.created_at,
    )


@router.post("/{task_id}/attachments/confirm", response_model=ProjectTaskAttachment, status_code=status.HTTP_201_CREATED)
def confirm_attachment_upload(
    task_id: int,
    attachment_data: AttachmentConfirmRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Confirm successful upload and create attachment record in database."""
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Check permissions
    is_assignee = task.assignee_id == current_user.id
    is_manager = False
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
        is_manager = True
    except:
        pass

    if not (is_manager or is_assignee):
        raise HTTPException(status_code=403, detail="Not authorized to confirm attachments for this task")

    # Create attachment record
    attachment = ProjectTaskAttachment(
        task_id=task_id,
        delivery_message_id=attachment_data.delivery_message_id,
        s3_key=attachment_data.s3_key,
        file_name=attachment_data.file_name,
        file_type=attachment_data.file_type,
        file_size=attachment_data.file_size,
        uploaded_by=current_user.id,
    )

    session.add(attachment)
    session.commit()
    session.refresh(attachment)

    return attachment



@router.post("/{task_id}/submit", status_code=status.HTTP_200_OK)
async def submit_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    Mark task as submitted. 
    This should be called after files, links or message are provided.
    """
    logger.debug(f"Marking task {task_id} as submitted by user {current_user.id}")
    
    task = session.get(ProjectTask, task_id)
    if not task:
        logger.debug(f"Task not found: {task_id}")
        raise HTTPException(status_code=404, detail="Task not found")

    project = session.get(Project, task.project_id)
    if not project:
        logger.debug(f"Project not found: {task.project_id}")
        raise HTTPException(status_code=404, detail="Project not found")

    # Authorization check
    is_assignee = task.assignee_id == current_user.id
    is_manager = False
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
        is_manager = True
        logger.debug(f"User {current_user.id} - {current_user.email} is channel manager")
    except Exception as e:
        logger.debug(f"User {current_user.id} - {current_user.email} is not channel manager: {str(e)}")

    if not (is_manager or is_assignee):
        logger.debug(f"User {current_user.id} - {current_user.email} not authorized for task {task_id}")
        raise HTTPException(status_code=403, detail="Not authorized to submit this task")

    # Buscar último delivery message
    delivery_msg = session.exec(
        select(DeliveryMessage)
        .where(DeliveryMessage.task_id == task_id, DeliveryMessage.type == "delivery")
        .order_by(DeliveryMessage.created_at.desc())
    ).first()

    if not delivery_msg:
        raise HTTPException(
            status_code=400, 
            detail="Cannot submit task without a delivery message."
        )

    # Attachments asociados al delivery_msg
    attachments = session.exec(
        select(ProjectTaskAttachment).where(ProjectTaskAttachment.delivery_message_id == delivery_msg.id)
    ).all()

    # Links asociados al delivery_msg
    links = session.exec(
        select(ProjectTaskExternalLink).where(ProjectTaskExternalLink.delivery_message_id == delivery_msg.id)
    ).all()

    # Validación: debe existir al menos un deliverable (mensaje, archivo o link)
    if not attachments and not links and not delivery_msg.message:
        raise HTTPException(
            status_code=400, 
            detail="Cannot submit task without deliverables. Add a message, upload files, or add links first."
        )

    # Marcar como submitted
    try:
        mark_task_as_submitted(task, session, logger)
        logger.debug(f"Successfully marked task {task_id} as submitted")
    except Exception as e:
        logger.debug(f"Failed to mark task as submitted: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to mark task as submitted: {str(e)}")

    session.commit()
    logger.debug(f"Task {task_id} submitted successfully")

    # Notificación
    if task.assignee_id:
        await create_notification(
            session,
            user_id=task.assignee_id,
            type="task_submitted",
            actor_id=current_user.id,
            object_type="task",
            object_id=task.id,
            data={"message": f"Task '{task.name}' has been submitted by {current_user.name}"}
        )

    return {
        "task_id": task_id,
        "status": "submitted",
        "deliverables_count": len(attachments) + len(links) + (1 if delivery_msg.message else 0),
        "message": "Task submitted successfully"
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

    # Delete from S3 using the s3_key
    try:
        s3_client = get_s3_client()
        bucket_name = os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME")
        s3_client.delete_object(Bucket=bucket_name, Key=attachment.s3_key)
    except Exception as e:
        logger.error(f"Failed to delete file from S3: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete file from S3: {str(e)}")

    session.delete(attachment)
    session.commit()


@router.get("/my-tasks", response_model=list[MyTaskResponse], status_code=status.HTTP_200_OK)
def get_tasks_by_collaborator(
    channel_name: Optional[str] = Query(None, description="Filter by channel name (partial match)"),
    project_name: Optional[str] = Query(None, description="Filter by project name (partial match)"),
    task_name: Optional[str] = Query(None, description="Filter by task name (partial match)"),
    deadline: Optional[date] = Query(None, description="Filter by specific deadline date (YYYY-MM-DD)"),
    status_id: Optional[int] = Query(None, description="Filter by task status ID"),
    priority_id: Optional[int] = Query(None, description="Filter by task priority ID"),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all tasks assigned to the current user with project and channel details.
    
    Optional filters:
    - **channel_name**: Filter by channel name (partial match, case-insensitive)
    - **project_name**: Filter by project name (partial match, case-insensitive)
    - **task_name**: Filter by task name (partial match, case-insensitive)
    - **deadline**: Filter by specific deadline date (format: YYYY-MM-DD)
    - **status_id**: Filter by task status ID (1=not_started, 2=in_progress, 3=submitted, 4=modification_requested, 5=completed)
    - **priority_id**: Filter by task priority ID
    """
    tasks_with_details = get_user_assigned_tasks(
        user_id=current_user.id,
        session=session,
        channel_name=channel_name,
        project_name=project_name,
        task_name=task_name,
        deadline=deadline,
        status_id=status_id,
        priority_id=priority_id
    )
    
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


# @router.get("/{task_id}/attachments", response_model=TaskAttachmentsAndLinksResponse, status_code=status.HTTP_200_OK)
# def list_task_attachments(
#     task_id: int,
#     current_user: User = Depends(get_current_user),
#     session: Session = Depends(get_session),
# ):
#     task = session.get(ProjectTask, task_id)
#     if not task:
#         raise HTTPException(status_code=404, detail="Task not found")
    
#     project = session.get(Project, task.project_id)
#     if not project:
#         raise HTTPException(status_code=404, detail="Project not found")

#     is_assignee = task.assignee_id == current_user.id
#     is_manager = False
#     try:
#         validate_user_is_channel_manager(current_user.id, project.channel_id, session)
#         is_manager = True
#     except:
#         pass

#     if not (is_manager or is_assignee):
#         raise HTTPException(status_code=403, detail="Not authorized to list this task's attachments")

#     # Get attachments
#     attachments = session.exec(
#         select(ProjectTaskAttachment).where(ProjectTaskAttachment.task_id == task_id)
#     ).all()

#     # Generate presigned download URLs for attachments
#     bucket_name = os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME")
#     attachments_with_urls = []
    
#     for attachment in attachments:
#         try:
#             download_url = generate_presigned_download_url(bucket_name, attachment.s3_key)
#             attachment_with_url = ProjectTaskAttachmentWithPresignedUrl(
#                 id=attachment.id,
#                 task_id=attachment.task_id,
#                 file_name=attachment.file_name,
#                 file_type=attachment.file_type,
#                 file_size=attachment.file_size,
#                 uploaded_by=attachment.uploaded_by,
#                 uploaded_at=attachment.uploaded_at,
#                 download_url=download_url
#             )
#             attachments_with_urls.append(attachment_with_url)
#         except Exception as e:
#             logger.error(f"Failed to generate download URL for attachment {attachment.id}: {str(e)}")
#             # Skip this attachment if URL generation fails
#             continue

#     # Get external links
#     external_links = session.exec(
#         select(ProjectTaskExternalLink).where(ProjectTaskExternalLink.task_id == task_id)
#     ).all()

#     user = None
#     if task.assignee_id:
#         user = session.get(User, task.assignee_id)

#     return TaskAttachmentsAndLinksResponse(
#         user=user,
#         attachments=attachments_with_urls,
#         external_links=external_links
#     ) 


@router.get("/{task_id}/attachments", response_model=TaskAttachmentsAndLinksResponse, status_code=status.HTTP_200_OK)
def list_task_attachments(
    task_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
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
    
    delivery_msg = get_last_delivery_message(session, task.id)
    req_mod_msg = get_last_req_mod_message(session, task.id)

    # Si no hay delivery message, devolvemos vacío
    if not delivery_msg:
        return TaskAttachmentsAndLinksResponse(
            user=None,
            attachments=[],
            external_links=[],
            delivery_message_id=None,
            text=None,
            req_text=req_mod_msg.message if req_mod_msg else "",
            created_at=None
        )

    # Attachments asociados al delivery_msg
    attachments = session.exec(
        select(ProjectTaskAttachment).where(ProjectTaskAttachment.delivery_message_id == delivery_msg.id)
    ).all()
    
    bucket_name = os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME")
    attachments_with_urls = []
    for attachment in attachments:
        try:
            download_url = generate_presigned_download_url(bucket_name, attachment.s3_key)
            attachments_with_urls.append(ProjectTaskAttachmentWithPresignedUrl(
                id=attachment.id,
                task_id=attachment.task_id,
                file_name=attachment.file_name,
                file_type=attachment.file_type,
                file_size=attachment.file_size,
                uploaded_by=attachment.uploaded_by,
                uploaded_at=attachment.uploaded_at,
                download_url=download_url
            ))
        except Exception as e:
            logger.error(f"Failed to generate download URL for attachment {attachment.id}: {str(e)}")
            continue
    
    # External links asociados al delivery_msg
    external_links = session.exec(
        select(ProjectTaskExternalLink).where(ProjectTaskExternalLink.delivery_message_id == delivery_msg.id)
    ).all()
    
    user = session.get(User, delivery_msg.user_id) if delivery_msg.user_id else None

    return TaskAttachmentsAndLinksResponse(
        user=user,
        attachments=attachments_with_urls,
        external_links=external_links,
        delivery_message_id=delivery_msg.id,
        text=delivery_msg.message,
        req_text=req_mod_msg.message if req_mod_msg else "",
        created_at=delivery_msg.created_at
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
async def request_task_modification(
    task_id: int,
    payload: RequestModificationPayload,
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
        select(TaskStatus).where(TaskStatus.name == TaskStatusEnum.modification_requested)
    ).first()
    
    create_request_modification_message(
        session=session,
        task_id=task.id,
        user_id=current_user.id,
        message=payload.text or "Modification requested"
    )
    
    if not requested_modification_status:
        raise HTTPException(status_code=500, detail="'requested_modification' status not found")
    
    task.status_id = requested_modification_status.id
    session.add(task)
    session.commit()
    session.refresh(task)
    # Notify assignee
    if task.assignee_id:
        await create_notification(
            session,
            user_id=task.assignee_id,
            type="task_modification_requested",
            actor_id=current_user.id,
            object_type="task",
            object_id=task.id,
            data={"message": f"Modification requested for task '{task.name}' by {current_user.name}"}
        )
    return task


@router.patch("/{task_id}/approve-delivery", response_model=ProjectTaskWithDetails, status_code=status.HTTP_200_OK)
async def approve_task_delivery(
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
    
    # Update the task status to 'completed'
    completed_status = session.exec(
        select(TaskStatus).where(TaskStatus.name == TaskStatusEnum.completed)
    ).first()
    
    if not completed_status:
        raise HTTPException(status_code=500, detail="'completed' status not found")
    
    task.status_id = completed_status.id
    session.add(task)
    session.flush()
    session.refresh(task)

    uncompleted_exists = session.exec(
        select(ProjectTask)
        .where(
            ProjectTask.project_id == project.id,
            ProjectTask.status_id != completed_status.id,
            ProjectTask.id != task.id  # Exclude the just-completed task
        )
    ).first()
    if not uncompleted_exists:
        set_project_status_completed(project, session)

    # Notify assignee
    if task.assignee_id:
        await create_notification(
            session,
            user_id=task.assignee_id,
            type="task_approved",
            actor_id=current_user.id,
            object_type="task",
            object_id=task.id,
            data={"message": f"Task '{task.name}' has been approved by {current_user.name}"}
        )
    # Build the detailed response
    task_details = build_task_with_details(task, session)
    return ProjectTaskWithDetails(**task_details)


@router.get("/{task_id}/attachments/{attachment_id}/preview", response_model=AttachmentPreviewResponse, status_code=status.HTTP_200_OK)
def preview_task_attachment(
    task_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    Generate a presigned URL for previewing a task attachment.
    Returns a URL that can be used in browsers or image viewers for preview.
    """
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Check permissions
    if not verify_user_has_task_access(current_user.id, task, project, session):
        raise HTTPException(status_code=403, detail="Not authorized to preview this attachment")

    # Get the specific attachment
    attachment = session.get(ProjectTaskAttachment, attachment_id)
    if not attachment or attachment.task_id != task_id:
        raise HTTPException(status_code=404, detail="Attachment not found")

    # Generate presigned URL for preview (longer expiration for preview usage)
    bucket_name = os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME")
    if not bucket_name:
        raise HTTPException(status_code=500, detail="S3 bucket not configured")
    
    try:
        preview_url = generate_presigned_download_url(
            bucket_name, 
            attachment.s3_key, 
            expiration=PREVIEW_URL_EXPIRATION_SECONDS
        )
        
        return AttachmentPreviewResponse(
            attachment_id=attachment.id,
            file_name=attachment.file_name,
            file_type=attachment.file_type,
            preview_url=preview_url,
            expires_in=PREVIEW_URL_EXPIRATION_SECONDS,
            message="Preview URL generated successfully"
        )
        
    except Exception as e:
        logger.error(f"Failed to generate preview URL for attachment {attachment_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate preview URL: {str(e)}")


@router.get("/{task_id}/attachments/{attachment_id}/download", response_model=AttachmentDownloadResponse, status_code=status.HTTP_200_OK)
def download_task_attachment(
    task_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    Generate a presigned URL for downloading a task attachment.
    Returns a URL optimized for file download with appropriate headers.
    """
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Check permissions
    if not verify_user_has_task_access(current_user.id, task, project, session):
        raise HTTPException(status_code=403, detail="Not authorized to download this attachment")

    # Get the specific attachment
    attachment = session.get(ProjectTaskAttachment, attachment_id)
    if not attachment or attachment.task_id != task_id:
        raise HTTPException(status_code=404, detail="Attachment not found")

    # Generate presigned URL for download with Content-Disposition header
    bucket_name = os.getenv("S3_TASK_ATTACHMENTS_BUCKET_NAME")
    if not bucket_name:
        raise HTTPException(status_code=500, detail="S3 bucket not configured")
    
    try:
        s3_client = get_s3_client()
        
        # Generate presigned URL with response-content-disposition for download
        download_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': bucket_name, 
                'Key': attachment.s3_key,
                'ResponseContentDisposition': f'attachment; filename="{attachment.file_name}"'
            },
            ExpiresIn=DOWNLOAD_URL_EXPIRATION_SECONDS
        )
        
        return AttachmentDownloadResponse(
            attachment_id=attachment.id,
            file_name=attachment.file_name,
            file_type=attachment.file_type,
            file_size=attachment.file_size,
            download_url=download_url,
            expires_in=DOWNLOAD_URL_EXPIRATION_SECONDS,
            message="Download URL generated successfully"
        )
        
    except Exception as e:
        logger.error(f"Failed to generate download URL for attachment {attachment_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate download URL: {str(e)}")
    
@router.delete("/{task_id}", response_model=None, status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Delete a task.
    """
    # Get task and project
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Check if user is channel manager
    try:
        validate_user_is_channel_manager(current_user.id, project.channel_id, session)
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only channel managers can delete tasks"
        )

    # Check if task status is not started
    current_status = session.get(TaskStatus, task.status_id)
    if current_status.name not in [TaskStatusEnum.not_started]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Only 'not_started' tasks can be deleted."
        )

    # Check if task is the last task in the project
    remaining_tasks = session.exec(select(ProjectTask).where(ProjectTask.project_id == project.id)).all()
    if len(remaining_tasks) == 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete the last task in a project"
        )
    
    # Delete task
    session.delete(task)
    session.commit()
    return None