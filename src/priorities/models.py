from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel


class PriorityEnum(str, Enum):
    """Enum for priority levels"""
    low = "low"
    medium = "medium"
    high = "high"


class PriorityBase(SQLModel):
    """Base model for priorities"""
    name: PriorityEnum


class Priority(PriorityBase, table=True):
    """Model for priorities"""
    __tablename__ = "priorities"
    
    id: Optional[int] = Field(default=None, primary_key=True)


# Request/Response models
class PriorityCreate(PriorityBase):
    """Schema for creating a new priority"""
    pass


class PriorityUpdate(SQLModel):
    """Schema for updating a priority"""
    name: Optional[PriorityEnum] = None


class PriorityPublic(PriorityBase):
    """Public schema for priorities"""
    id: int
