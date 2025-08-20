from datetime import datetime
from typing import List, Optional

from sqlmodel import Field, SQLModel

from src.template_tasks.schemas import (TemplateTaskCreateItem,
                                       TemplateTaskPublic)


class ProjectTemplateCreate(SQLModel):
    """Schema for creating a new project template"""
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int] = None


class ProjectTemplateCreateWithTasks(SQLModel):
    """Schema for creating a new project template with its tasks"""
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int] = None
    tasks: List[TemplateTaskCreateItem] = Field(min_items=1, description="List of tasks to create")


class ProjectTemplateCreateWithTaskNames(SQLModel):
    """Schema for creating a new project template with simple task names (legacy)"""
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int] = None
    task_names: List[str] = Field(min_items=1, description="List of task names in order")


class ProjectTemplateUpdate(SQLModel):
    """Schema for updating a project template (name only)"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)


class ProjectTemplatePublic(SQLModel):
    """Public schema for project templates"""
    id: int
    name: str = Field(min_length=1, max_length=200)
    channel_id: Optional[int]
    created_by: int
    created_at: datetime


class ProjectTemplateListItem(SQLModel):
    """Schema for project template list items (only name and id)"""
    id: int
    name: str


class ProjectTemplateWithDetails(ProjectTemplatePublic):
    """Extended project template schema with related details"""
    channel_name: Optional[str]
    creator_name: str
    task_count: int


class ProjectTemplateWithTasks(ProjectTemplatePublic):
    """Project template schema with tasks"""
    tasks: List[TemplateTaskPublic] = Field(default_factory=list)