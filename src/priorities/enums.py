from enum import Enum

class PriorityEnum(str, Enum):
    """Enum for priority levels"""
    low = "low"
    medium = "medium"
    high = "high"
