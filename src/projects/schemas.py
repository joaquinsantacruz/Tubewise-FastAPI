from datetime import date, datetime
from typing import Optional

from sqlmodel import SQLModel

from src.projects.enums import ProjectStatusEnum

    
class ProjectStatusCreate(SQLModel):
    """Schema for creating a new project status"""
    name: ProjectStatusEnum


class ProjectStatusUpdate(SQLModel):
    """Schema for updating a project status"""
    name: Optional[ProjectStatusEnum] = None


class ProjectStatusPublic(SQLModel):
    """Public schema for project statuses"""
    id: int
    name: ProjectStatusEnum


class ProjectCreate(SQLModel):
    """Schema for creating a new project"""
    publish_date: Optional[date] = None
    idea_id: int
    channel_id: int
    status_id: int
    template_id: Optional[int] = None


class ProjectUpdate(SQLModel):
    """Schema for updating a project"""
    publish_date: Optional[date] = None
    status_id: Optional[int] = None
    template_id: Optional[int] = None


class ProjectPublic(SQLModel):
    """Public schema for projects"""
    id: int
    publish_date: Optional[date] = None
    idea_id: int
    channel_id: int
    created_by: int
    status_id: int
    template_id: Optional[int]
    created_at: datetime
    freelance: Optional[bool] = None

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
    priority_id: int
    actions: str