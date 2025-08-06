from datetime import date, datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from src.ideas.models import Idea
    from src.project_tasks.models import ProjectTask
    from src.project_templates.models import ProjectTemplate
    from src.users.models import User
    from src.workspaceChannels.models import WorkspaceChannel


class ProjectStatusEnum(str, Enum):
    """Enum for project status"""
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"


class ProjectStatusBase(SQLModel):
    """Base model for project statuses"""
    name: ProjectStatusEnum


class ProjectStatus(ProjectStatusBase, table=True):
    """Model for project statuses"""
    __tablename__ = "project_statuses"
    
    id: Optional[int] = Field(default=None, primary_key=True)


class ProjectBase(SQLModel):
    """Base model for projects"""
    publish_date: Optional[date] = None


class Project(ProjectBase, table=True):
    """Model for projects"""
    __tablename__ = "projects"
        
    id: Optional[int] = Field(default=None, primary_key=True)
    idea_id: int = Field(foreign_key="ideas.id", index=True)
    channel_id: int = Field(foreign_key="workspace_channels.id", index=True)
    created_by: int = Field(foreign_key="users.id", index=True)
    status_id: int = Field(foreign_key="project_statuses.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    template_id: Optional[int] = Field(default=None, foreign_key="project_templates.id", index=True)
    
    #Relationships
    idea: "Idea" = Relationship()
    channel: "WorkspaceChannel" = Relationship()
    creator: "User" = Relationship()
    status: ProjectStatus = Relationship()
    template: Optional["ProjectTemplate"] = Relationship()
    tasks: List["ProjectTask"] = Relationship(back_populates="project")

    def __init__(self, idea_id: int, channel_id: int, created_by: int, template_id: Optional[int] = None, **kwargs):
        """Initialize project with default values"""
        super().__init__(**kwargs)
        self.idea_id = idea_id
        self.channel_id = channel_id
        self.created_by = created_by
        self.status_id = 1
        self.template_id = template_id
        self.created_at = datetime.now(timezone.utc)
        


# Request/Response models
class ProjectStatusCreate(ProjectStatusBase):
    """Schema for creating a new project status"""
    pass


class ProjectStatusUpdate(SQLModel):
    """Schema for updating a project status"""
    name: Optional[ProjectStatusEnum] = None


class ProjectStatusPublic(ProjectStatusBase):
    """Public schema for project statuses"""
    id: int


class ProjectCreate(ProjectBase):
    """Schema for creating a new project"""
    idea_id: int
    channel_id: int
    status_id: int
    template_id: Optional[int] = None


class ProjectUpdate(SQLModel):
    """Schema for updating a project"""
    publish_date: Optional[date] = None
    status_id: Optional[int] = None
    template_id: Optional[int] = None


class ProjectPublic(ProjectBase):
    """Public schema for projects"""
    id: int
    idea_id: int
    channel_id: int
    created_by: int
    status_id: int
    template_id: Optional[int]
    created_at: datetime
    

class ProjectWithDetails(ProjectPublic):
    """Extended project schema with related details"""
    idea_title: str
    channel_name: str
    creator_name: str
    status_name: str


class ProjectDetailsWithActions(ProjectWithDetails):
    """Project details with actions available for the channel manager"""
    total_tasks: int
    completed_tasks: int
    uncompleted_tasks: int
    actions: str