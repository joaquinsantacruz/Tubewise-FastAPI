# Import all models to ensure they are registered with SQLModel
from src.users.models import User
from src.users.schemas import UserCreate, UserUpdate, UserPublic, UserLogin
from src.workspaces.models import Workspace
from src.workspaces.schemas import (
    WorkspaceCreate, WorkspaceUpdate, WorkspacePublic, WorkspaceWithDetails
)
from src.workspaceChannels.models import WorkspaceChannel, ChannelUser
from src.workspaceChannels.schemas import (
    WorkspaceChannelCreate, WorkspaceChannelUpdate, 
    WorkspaceChannelPublic, WorkspaceChannelWithDetails,
    ChannelUserCreate, ChannelUserUpdate, ChannelUserPublic
)
from src.roles.models import Role
from src.roles.schemas import RoleCreate, RoleUpdate, RolePublic
from src.priorities.models import Priority
from src.priorities.schemas import PriorityCreate, PriorityUpdate, PriorityPublic
from src.categories.models import Category, IdeaCategory
from src.categories.schemas import (
    CategoryCreate, CategoryUpdate, CategoryPublic, CategoryWithDetails,
    IdeaCategoryCreate, IdeaCategoryPublic
)
from src.ideas.models import Idea, IdeaState
from src.ideas.schemas import (
    IdeaCreate, IdeaUpdate, IdeaPublic, IdeaWithDetails, ProjectConversionRequest,
    IdeaStateCreate, IdeaStateUpdate, IdeaStatePublic
)
from src.projects.models import Project, ProjectStatus
from src.projects.schemas import (
    ProjectCreate, ProjectUpdate, ProjectPublic, ProjectWithDetails,
    ProjectDetailsWithActions,
    ProjectStatusCreate, ProjectStatusUpdate, ProjectStatusPublic
)
from src.workspaceChannelInvites.models import WorkspaceChannelInvite
from src.workspaceChannelInvites.schemas import (
    WorkspaceChannelInviteCreate, WorkspaceChannelInvitePublic
)
from src.project_templates.models import ProjectTemplate
from src.project_templates.schemas import (
    ProjectTemplateCreate, ProjectTemplateCreateWithTasks, ProjectTemplateCreateWithTaskNames,
    ProjectTemplateUpdate, ProjectTemplatePublic, ProjectTemplateWithDetails, ProjectTemplateWithTasks,
    ProjectTemplateListItem
)
from src.template_tasks.models import TemplateTask
from src.template_tasks.schemas import (
    TemplateTaskCreate, TemplateTaskUpdate, TemplateTaskPublic,
    TemplateTaskCreateItem, TemplateTaskUpdateItem
)
from src.project_tasks.models import (
    ProjectTask, ProjectTaskAttachment,
    ProjectTaskExternalLink, TaskStatus,
)
from src.project_tasks.schemas import (
    ProjectTaskCreate, ProjectTaskUpdate, ProjectTaskPublic, ProjectTaskPublicWithUser,
    ProjectTaskWithDetails, TaskWithDetails,
    ProjectTaskAttachmentCreate, ProjectTaskAttachmentUpdate, 
    ProjectTaskAttachmentPublic, ProjectTaskExternalLinkCreate,
    ProjectTaskExternalLinkUpdate, ProjectTaskExternalLinkPublic,
    TaskStatusCreate, TaskStatusUpdate, TaskStatusPublic,
    FreestyleTaskCreate, MyTaskResponse, MyTasksListResponse,
    AttachmentUploadRequest, AttachmentUploadResponse, AttachmentConfirmRequest,
    TaskDeliveryRequest, TaskDeliveryResponse, TaskAttachmentsAndLinksResponse,
    AttachmentPreviewResponse, AttachmentDownloadResponse,
    ProjectTaskAttachmentWithPresignedUrl, FileUploadUrlResponse
)
from src.chat.models import (
    ChatGroup, ChatGroupMessage, ChatProjectThread, ChatProjectMessage,
    ChatTaskThread, ChatTaskMessage, UnreadCount
)
from src.notifications.models import Notification

__all__ = [
    # Users
    "User", "UserCreate", "UserUpdate", "UserPublic", "UserLogin",
    
    # Workspaces
    "Workspace", "WorkspaceCreate", "WorkspaceUpdate", "WorkspacePublic", "WorkspaceWithDetails",
    
    # Workspace Channels
    "WorkspaceChannel", "WorkspaceChannelCreate", "WorkspaceChannelUpdate", 
    "WorkspaceChannelPublic", "WorkspaceChannelWithDetails",
    "ChannelUser", "ChannelUserCreate", "ChannelUserUpdate", "ChannelUserPublic",
    
    # Roles
    "Role", "RoleCreate", "RoleUpdate", "RolePublic",
    
    # Priorities
    "Priority", "PriorityCreate", "PriorityUpdate", "PriorityPublic",
    
    # Categories
    "Category", "CategoryCreate", "CategoryUpdate", "CategoryPublic", "CategoryWithDetails",
    "IdeaCategory", "IdeaCategoryCreate", "IdeaCategoryPublic",
    
    # Ideas
    "Idea", "IdeaCreate", "IdeaUpdate", "IdeaPublic", "IdeaWithDetails", "ProjectConversionRequest",
    "IdeaState", "IdeaStateCreate", "IdeaStateUpdate", "IdeaStatePublic",
    
    # Projects
    "Project", "ProjectCreate", "ProjectUpdate", "ProjectPublic", "ProjectWithDetails", 
    "ProjectDetailsWithActions",
    "ProjectStatus", "ProjectStatusCreate", "ProjectStatusUpdate", "ProjectStatusPublic",

    # Workspace Channel Invites
    "WorkspaceChannelInvite", "WorkspaceChannelInviteCreate", "WorkspaceChannelInvitePublic",
    
    # Project Templates
    "ProjectTemplate", "ProjectTemplateCreate", "ProjectTemplateCreateWithTasks", "ProjectTemplateCreateWithTaskNames",
    "ProjectTemplateUpdate", "ProjectTemplatePublic", "ProjectTemplateWithDetails", "ProjectTemplateWithTasks",
    "ProjectTemplateListItem",
    
    # Template Tasks
    "TemplateTask", "TemplateTaskCreate", "TemplateTaskUpdate", "TemplateTaskPublic",
    "TemplateTaskCreateItem", "TemplateTaskUpdateItem",
    
    # Project Tasks
    "ProjectTask", "ProjectTaskCreate", "ProjectTaskUpdate", "ProjectTaskPublic", "ProjectTaskPublicWithUser",
    "ProjectTaskWithDetails", "TaskWithDetails",
    "ProjectTaskAttachment", "ProjectTaskAttachmentCreate", "ProjectTaskAttachmentUpdate", 
    "ProjectTaskAttachmentPublic", "ProjectTaskAttachmentWithPresignedUrl",
    "ProjectTaskExternalLink", "ProjectTaskExternalLinkCreate", 
    "ProjectTaskExternalLinkUpdate", "ProjectTaskExternalLinkPublic",
    "TaskStatus", "TaskStatusCreate", "TaskStatusUpdate", "TaskStatusPublic",
    "FreestyleTaskCreate", "MyTaskResponse", "MyTasksListResponse",
    "AttachmentUploadRequest", "AttachmentUploadResponse", "AttachmentConfirmRequest",
    "TaskDeliveryRequest", "TaskDeliveryResponse", "TaskAttachmentsAndLinksResponse",
    "AttachmentPreviewResponse", "AttachmentDownloadResponse", "FileUploadUrlResponse",
    
    # Chat
    "ChatGroup", "ChatGroupMessage", "ChatProjectThread", "ChatProjectMessage",
    "ChatTaskThread", "ChatTaskMessage", "UnreadCount",
    
    # Notifications
    "Notification"
]
