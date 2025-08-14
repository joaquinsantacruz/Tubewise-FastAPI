from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel


class RoleEnum(str, Enum):
    """Enum for user roles in channels"""
    channel_manager = "channel_manager"
    collaborator = "collaborator"


class RoleBase(SQLModel):
    """Base model for roles"""
    name: RoleEnum


class Role(RoleBase, table=True):
    """Model for roles"""
    __tablename__ = "roles"
    
    id: Optional[int] = Field(default=None, primary_key=True)


# Request/Response models
class RoleCreate(RoleBase):
    """Schema for creating a new role"""
    pass


class RoleUpdate(SQLModel):
    """Schema for updating a role"""
    name: Optional[RoleEnum] = None


class RolePublic(RoleBase):
    """Public schema for roles"""
    id: int
