from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from src.project_tasks.models import ProjectTask
    from src.project_templates.models import ProjectTemplate


class TemplateTask(SQLModel, table=True):
    """Model for template tasks"""
    __tablename__ = "template_tasks"
    __table_args__ = {"extend_existing": True}
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=200)
    template_id: int = Field(foreign_key="project_templates.id", index=True)
    default_collaborator_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    auto_assign: bool = Field(default=False, description="Whether to auto-assign this task to the default collaborator")
    order: int = Field(description="Order of the task in the template")
    
    # Relationships
    template: "ProjectTemplate" = Relationship(back_populates="template_tasks")
    project_tasks: List["ProjectTask"] = Relationship(back_populates="template_task")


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
