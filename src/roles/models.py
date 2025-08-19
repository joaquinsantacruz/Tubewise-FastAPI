from typing import Optional

from sqlmodel import Field, SQLModel

from src.roles.enums import RoleEnum


class Role(SQLModel, table=True):
    """Model for roles"""
    __tablename__ = "roles"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: RoleEnum