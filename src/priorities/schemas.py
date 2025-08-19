from typing import Optional

from sqlmodel import SQLModel

from src.priorities.enums import PriorityEnum

class PriorityCreate(SQLModel):
    """Schema for creating a new priority"""
    name: PriorityEnum


class PriorityUpdate(SQLModel):
    """Schema for updating a priority"""
    name: Optional[PriorityEnum] = None


class PriorityPublic(SQLModel):
    """Public schema for priorities"""
    id: int
    name: PriorityEnum