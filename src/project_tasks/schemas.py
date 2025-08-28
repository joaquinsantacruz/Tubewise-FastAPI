from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel
from sqlmodel import Field, SQLModel

from src.project_tasks.enums import TaskStatusEnum
from src.users.schemas import UserPublic


class TaskStatusCreate(SQLModel):
    """Schema for creating a new task status"""
    name: TaskStatusEnum


class TaskStatusUpdate(SQLModel):
    """Schema for updating a task status"""
    name: Optional[TaskStatusEnum] = None


class TaskStatusPublic(SQLModel):
    """Public schema for task statuses"""
    id: int
    name: TaskStatusEnum


class ProjectTaskCreate(SQLModel):
    """Schema for creating a new project task"""
    project_id: int
    template_task_id: Optional[int] = None
    is_from_template: bool = False
    name: str = Field(min_length=1, max_length=200)
    instruction: Optional[str] = None
    assignee_id: Optional[int] = None
    deadline: Optional[date] = None
    priority_id: int
    status_id: int


class ProjectTaskUpdate(BaseModel):
    """Schema for updating a project task"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    instruction: Optional[str] = None
    assignee_id: Optional[int] = None
    deadline: Optional[date] = None
    priority_id: Optional[int] = None
    status_id: Optional[int] = None


class ProjectTaskPublic(SQLModel):
    """Public schema for project tasks"""
    id: int
    project_id: int
    template_task_id: Optional[int]
    is_from_template: bool
    name: str
    instruction: Optional[str]
    assignee_id: Optional[int]
    deadline: Optional[date]
    priority_id: int
    status_id: int
    created_by: Optional[int]
    created_at: datetime
    order: Optional[int]
    
    
class ProjectTaskPublicWithUser(SQLModel):
    """Public schema for project tasks"""
    id: int
    project_id: int
    template_task_id: Optional[int]
    is_from_template: bool
    name: str
    instruction: Optional[str]
    assignee_id: Optional[int]
    deadline: Optional[date]
    priority_id: int
    status_id: int
    created_by: Optional[int]
    created_at: datetime
    order: Optional[int]
    user: Optional[UserPublic]


class ProjectTaskWithDetails(ProjectTaskPublic):
    """Extended project task schema with related details"""
    project_title: str
    template_task_name: Optional[str]
    assignee_name: Optional[str]
    creator_name: Optional[str]
    priority_name: str
    status_name: str


class ProjectTaskAttachmentCreate(SQLModel):
    """Schema for creating a task attachment"""
    task_id: int
    s3_key: str
    file_name: str
    file_type: Optional[str] = None
    file_size: Optional[int] = None


class ProjectTaskAttachmentUpdate(SQLModel):
    """Schema for updating a task attachment"""
    s3_key: Optional[str] = None
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    file_size: Optional[int] = None


class ProjectTaskAttachmentPublic(SQLModel):
    """Public schema for task attachments"""
    id: int
    task_id: int
    s3_key: str
    file_name: str
    file_type: Optional[str]
    file_size: Optional[int]
    uploaded_by: int
    uploaded_at: datetime


class ProjectTaskExternalLinkCreate(SQLModel):
    """Schema for creating a task external link"""
    task_id: int
    url: str
    url_description: Optional[str] = None


class ProjectTaskExternalLinkUpdate(SQLModel):
    """Schema for updating a task external link"""
    url: Optional[str] = None
    url_description: Optional[str] = None


class ProjectTaskExternalLinkPublic(SQLModel):
    """Public schema for task external links"""
    id: int
    task_id: int
    url: str
    url_description: Optional[str]
    uploaded_by: int
    uploaded_at: datetime


class TaskWithDetails(BaseModel):
    tasks: List[ProjectTaskPublicWithUser]


class MyTaskResponse(SQLModel):
    """Response model for user's assigned tasks with project and channel details"""
    channel_name: str
    channel_logo: Optional[str]
    project_name: str
    task: ProjectTaskPublic


class MyTasksListResponse(SQLModel):
    """Response model for list of user's assigned tasks"""
    tasks: List[MyTaskResponse]


class DeliveryLink(BaseModel):
    url: str
    url_description: Optional[str] = None


class ProjectTaskAttachmentWithPresignedUrl(SQLModel):
    """Attachment schema with presigned URL for frontend access"""
    id: int
    task_id: int
    file_name: str
    file_type: Optional[str]
    file_size: Optional[int]
    uploaded_by: int
    uploaded_at: datetime
    download_url: str


class AttachmentUploadRequest(BaseModel):
    """Request model for initiating file upload"""
    file_name: str
    file_type: Optional[str] = None
    file_size: int


class AttachmentUploadResponse(SQLModel):
    """Response model for file upload initiation"""
    upload_url: str
    upload_fields: dict
    s3_key: str
    max_file_size: int
    expires_in: int


class AttachmentConfirmRequest(BaseModel):
    """Request model for confirming file upload"""
    s3_key: str
    file_name: str
    file_size: int
    file_type: Optional[str] = None
    delivery_message_id: Optional[int] = None 

class FileUploadRequest(BaseModel):
    """Request model for a single file upload"""
    file_name: str
    file_size: int
    file_type: Optional[str] = None


class LinkRequest(BaseModel):
    """Request model for external links"""
    url: str
    url_description: Optional[str] = None


class TaskDeliveryRequest(BaseModel):
    """Request model for task delivery with files and links"""
    files: Optional[List[FileUploadRequest]] = Field(default_factory=list)
    links: Optional[List[LinkRequest]] = Field(default_factory=list)
    message: Optional[str] = None


class FileUploadUrlResponse(SQLModel):
    """Response model for individual file upload URL"""
    file_name: str
    upload_url: str
    upload_fields: dict
    s3_key: str
    max_file_size: int
    expires_in: int
    delivery_message_id: Optional[int] = None 


class TaskDeliveryResponse(SQLModel):
    """Response model for task delivery preparation"""
    files_upload_urls: List[FileUploadUrlResponse] = Field(default_factory=list)
    links_saved: int
    message: str
    next_steps: str
    task_ready_for_submission: bool
    delivery_message_id: int
    delivery_text: str


class TaskAttachmentsAndLinksResponse(SQLModel):
    """Response model for task attachments and external links"""
    user: Optional[UserPublic] = None
    attachments: List[ProjectTaskAttachmentWithPresignedUrl] = Field(default_factory=list)
    external_links: List[ProjectTaskExternalLinkPublic] = Field(default_factory=list)
    delivery_message_id: Optional[int] = None
    text: Optional[str] = None
    req_text: Optional[str] = None
    created_at: Optional[datetime] = None

class AttachmentPreviewResponse(SQLModel):
    """Response model for attachment preview URL"""
    attachment_id: int
    file_name: str
    file_type: Optional[str]
    preview_url: str
    expires_in: int
    message: str


class AttachmentDownloadResponse(SQLModel):
    """Response model for attachment download URL"""
    attachment_id: int
    file_name: str
    file_type: Optional[str]
    file_size: Optional[int]
    download_url: str
    expires_in: int
    message: str


class FreestyleTaskCreate(SQLModel):
    """Schema for creating a freestyle task"""
    task_name: str
    assignee_id: int
    instructions: str
    deadline: Optional[date] = None
    channel_id: int