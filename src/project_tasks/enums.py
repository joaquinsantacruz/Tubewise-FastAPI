from enum import Enum

class TaskStatusEnum(str, Enum):
    """Enum for task status"""
    not_started = "not_started"
    in_progress = "in_progress"
    submitted = "submitted"
    modification_requested = "modification_requested"
    completed = "completed"