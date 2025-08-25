from typing import Optional

from sqlmodel import Field, SQLModel


class TemplateTaskCreateItem(SQLModel):
    """Schema for creating individual template tasks"""
    name: str = Field(min_length=1, max_length=200, description="Task name")
    default_collaborator_id: Optional[int] = Field(default=None, description="Default user to assign this task to")
    auto_assign: bool = Field(default=False, description="Whether to auto-assign this task to the default collaborator")
    order: int = Field(ge=1, description="Order position of the task (starting from 1)")


class TemplateTaskUpdateItem(SQLModel):
    """Schema for updating individual template tasks"""
    id: Optional[int] = Field(default=None, description="Task ID - if provided, will update existing task")
    name: Optional[str] = Field(default=None, min_length=1, max_length=200, description="Task name")
    default_collaborator_id: Optional[int] = Field(default=None, description="Default user to assign this task to")
    auto_assign: Optional[bool] = Field(default=None, description="Whether to auto-assign this task to the default collaborator")
    order: Optional[int] = Field(default=None, ge=1, description="Order position of the task")


class TemplateTaskCreate(SQLModel):
    """Schema for creating a new template task"""
    name: str = Field(min_length=1, max_length=200)
    template_id: int
    default_collaborator_id: Optional[int] = Field(default=None, description="Default user to assign this task to")
    auto_assign: bool = Field(default=False, description="Whether to auto-assign this task to the default collaborator")


class TemplateTaskUpdate(SQLModel):
    """Schema for updating a template task"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    default_collaborator_id: Optional[int] = Field(default=None, description="Default user to assign this task to (null to remove)")
    auto_assign: Optional[bool] = Field(default=None, description="Whether to auto-assign this task to the default collaborator")
    order: Optional[int] = None

class TemplateTaskPublic(SQLModel):
    """Public schema for template tasks"""
    id: int
    name: str
    template_id: int
    default_collaborator_id: Optional[int]
    auto_assign: bool
    order: Optional[int] = None
