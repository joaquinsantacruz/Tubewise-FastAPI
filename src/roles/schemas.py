from typing import Optional

from sqlmodel import SQLModel

from src.roles.enums import RoleEnum


class RoleCreate(SQLModel):
    """Schema for creating a new role"""
    name: RoleEnum


class RoleUpdate(SQLModel):
    """Schema for updating a role"""
    name: Optional[RoleEnum] = None


class RolePublic(SQLModel):
    """Public schema for roles"""
    id: int
    name: RoleEnum
