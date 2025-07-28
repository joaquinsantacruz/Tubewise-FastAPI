# Import all models to ensure they are registered with SQLModel
from src.auth.models import Token
from src.users.models import User, UserCreate, UserUpdate, UserPublic, UserLogin
from src.workspaces.models import (
    Workspace, WorkspaceCreate, WorkspaceUpdate, WorkspacePublic, WorkspaceWithDetails
)
from src.workspaceChannels.models import (
    WorkspaceChannel, WorkspaceChannelCreate, WorkspaceChannelUpdate, 
    WorkspaceChannelPublic, WorkspaceChannelWithDetails,
    ChannelUser, ChannelUserCreate, ChannelUserUpdate, ChannelUserPublic
)
from src.roles.models import Role, RoleCreate, RoleUpdate, RolePublic
from src.priorities.models import Priority, PriorityCreate, PriorityUpdate, PriorityPublic
from src.categories.models import (
    Category, CategoryCreate, CategoryUpdate, CategoryPublic, CategoryWithDetails,
    IdeaCategory, IdeaCategoryCreate, IdeaCategoryPublic
)
from src.ideas.models import (
    Idea, IdeaCreate, IdeaUpdate, IdeaPublic, IdeaWithDetails, ProjectConversionRequest,
    IdeaState, IdeaStateCreate, IdeaStateUpdate, IdeaStatePublic
)
from src.projects.models import (
    Project, ProjectCreate, ProjectUpdate, ProjectPublic, ProjectWithDetails,
    ProjectStatus, ProjectStatusCreate, ProjectStatusUpdate, ProjectStatusPublic
)
from src.workspaceChannelInvites.models import (
    WorkspaceChannelInvite, WorkspaceChannelInviteCreate, WorkspaceChannelInvitePublic
)
from src.project_templates.models import (
    ProjectTemplate, ProjectTemplateCreate, ProjectTemplateCreateWithTasks, ProjectTemplateCreateWithTaskNames,
    ProjectTemplateUpdate, ProjectTemplatePublic, ProjectTemplateWithDetails, ProjectTemplateWithTasks,
    ProjectTemplateListItem
)
from src.template_tasks.models import (
    TemplateTask, TemplateTaskCreate, TemplateTaskUpdate, TemplateTaskPublic,
    TemplateTaskCreateItem, TemplateTaskUpdateItem
)
from src.project_tasks.models import (
    ProjectTask, ProjectTaskCreate, ProjectTaskUpdate, ProjectTaskPublic, ProjectTaskPublicWithUser,
    ProjectTaskWithDetails, ProjectTaskAttachment, ProjectTaskAttachmentCreate, ProjectTaskAttachmentUpdate, 
    ProjectTaskAttachmentPublic, ProjectTaskExternalLink, ProjectTaskExternalLinkCreate, 
    ProjectTaskExternalLinkUpdate, ProjectTaskExternalLinkPublic, TaskStatus, TaskStatusCreate, 
    TaskStatusUpdate, TaskStatusPublic
)
from src.chat.models import (
    ChatGroup, ChatGroupMessage, ChatProjectThread, ChatProjectMessage,
    ChatTaskThread, ChatTaskMessage
)

from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, SQLModel
from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB

class Notification(SQLModel, table=True):
    __tablename__ = "notifications"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    channel_id: Optional[int] = Field(default=None)
    is_broadcast: bool = Field(default=False)
    type: str = Field(index=True, max_length=64)
    actor_id: Optional[int] = Field(default=None, foreign_key="users.id")
    object_type: str = Field(max_length=64)
    object_id: int
    data: Optional[dict] = Field(default=None, sa_column=Column(JSONB))
    is_read: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})

__all__ = [
    # Auth
    "Token",
    
    # Users
    "User", "UserCreate", "UserUpdate", "UserPublic", "UserLogin",
    
    # Workspaces
    "Workspace", "WorkspaceCreate", "WorkspaceUpdate", "WorkspacePublic", "WorkspaceWithDetails",
    
    # Channels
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
    "ProjectStatus", "ProjectStatusCreate", "ProjectStatusUpdate", "ProjectStatusPublic",
    
    # Tasks
    "Task", "TaskCreate", "TaskUpdate", "TaskPublic", "TaskWithDetails",
    "TaskStatus", "TaskStatusCreate", "TaskStatusUpdate", "TaskStatusPublic",
    "TaskAttachment", "TaskAttachmentCreate", "TaskAttachmentUpdate", "TaskAttachmentPublic",
    "TaskNote", "TaskNoteCreate", "TaskNoteUpdate", "TaskNotePublic",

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
    "ProjectTaskWithDetails", "ProjectTaskAttachment", "ProjectTaskAttachmentCreate", "ProjectTaskAttachmentUpdate", 
    "ProjectTaskAttachmentPublic", "ProjectTaskExternalLink", "ProjectTaskExternalLinkCreate", 
    "ProjectTaskExternalLinkUpdate", "ProjectTaskExternalLinkPublic", "TaskStatus", "TaskStatusCreate", 
    "TaskStatusUpdate", "TaskStatusPublic"
    
    # Chat
    "ChatGroup", "ChatGroupMessage", "ChatProjectThread", "ChatProjectMessage",
    "ChatTaskThread", "ChatTaskMessage",
]

__all__.append("Notification")
