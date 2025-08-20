from typing import Optional

from sqlmodel import Field, SQLModel

from src.priorities.enums import PriorityEnum


class Priority(SQLModel, table=True):
    """Model for priorities"""
    __tablename__ = "priorities"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: PriorityEnum