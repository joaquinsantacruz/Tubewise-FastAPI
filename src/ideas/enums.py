from enum import Enum

class IdeaStateEnum(str, Enum):
    scrapped = "scrapped"
    idea = "idea"
    project = "project"