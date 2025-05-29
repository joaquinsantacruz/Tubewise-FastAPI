from enum import IntEnum
from typing import Optional, TYPE_CHECKING
from sqlmodel import Field, SQLModel, Relationship

if TYPE_CHECKING:
    from src.projects.models import ProjectDetail

class StepStatus(IntEnum):
    PENDING = 0
    IN_PROGRESS = 1
    COMPLETED = 2

class StepBase(SQLModel):
    name: str = Field(max_length=100)
    status: StepStatus = Field(default=StepStatus.PENDING)
    order: int = Field(default=0)

class Step(StepBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projectdetail.id")

    project: ProjectDetail = Relationship(back_populates="steps")

class StepCreate(StepBase):
    project_id: int

class StepUpdate(SQLModel):
    name: Optional[str] = None
    status: Optional[StepStatus] = None
    order: Optional[int] = None

class StepPublic(StepBase):
    id: int
    project_id: int
