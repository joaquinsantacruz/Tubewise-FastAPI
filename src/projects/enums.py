from enum import Enum

class ProjectStatusEnum(str, Enum):
    """Enum for project status"""
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"