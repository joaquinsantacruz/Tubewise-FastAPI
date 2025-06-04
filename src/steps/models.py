from datetime import datetime, timezone
from enum import IntEnum
from typing import Optional, List
from sqlmodel import Field, SQLModel, Relationship
import sqlalchemy as sa


class StepStatus(IntEnum):
    """Enum for step status levels"""
    NOT_STARTED = 0
    IN_PROGRESS = 1
    COMPLETED = 2
    OVERDUE = 3

class StepBase(SQLModel):
    """Base model for steps"""
    name: str = Field(max_length=100)


class Step(StepBase, table=True):
    """Model for steps"""
    id: Optional[int] = Field(default=None, primary_key=True)
    
    # Many-to-many relationship with ProjectDetail through ProjectDetailStep
    projects: List["ProjectDetailStep"] = Relationship(back_populates="step")
    
    __tablename__ = "steps"


class ProjectDetailStep(SQLModel, table=True):
    """Intermediate model for many-to-many relationship between ProjectDetail and Step"""
    __tablename__ = "project_details_steps"
    
    project_detail_id: int = Field(foreign_key="project_details.id", primary_key=True)
    step_id: int = Field(foreign_key="steps.id", primary_key=True)
    
    # Status specific to this project-step combination
    status: StepStatus = Field(
        default=StepStatus.NOT_STARTED,
        sa_column=sa.Column(sa.Integer, nullable=False)
    )
    
    # Optional order for steps within a project
    order: Optional[int] = Field(default=None)
    
    # Timestamps for this specific project-step relationship
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Relationships
    project: "ProjectDetail" = Relationship(back_populates="steps")
    step: Step = Relationship(back_populates="projects")

class StepCreate(StepBase):
    """Schema for creating a new step"""
    pass

class StepUpdate(SQLModel):
    """Schema for updating a step"""
    name: Optional[str] = None

class StepPublic(StepBase):
    """Public schema for steps"""
    id: int

class ProjectDetailStepCreate(SQLModel):
    """Schema for creating a project-step relationship"""
    project_detail_id: int
    step_id: int
    status: StepStatus = StepStatus.NOT_STARTED
    order: Optional[int] = None

class ProjectDetailStepUpdate(SQLModel):
    """Schema for updating a project-step relationship"""
    status: Optional[StepStatus] = None
    order: Optional[int] = None

class ProjectDetailStepPublic(SQLModel):
    """Public schema for project-step relationship"""
    project_detail_id: int
    step_id: int
    status: StepStatus
    order: Optional[int] = None
    created_at: datetime
    updated_at: datetime