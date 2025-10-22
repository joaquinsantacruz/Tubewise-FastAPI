from enum import Enum

class RoleEnum(str, Enum):
    """Enum for user roles in channels"""
    channel_manager = "channel_manager"
    assistant_manager = "assistant_manager"
    collaborator = "collaborator"