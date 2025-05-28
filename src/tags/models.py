from sqlmodel import Field, SQLModel, Relationship
from typing import Optional, List

class Tag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    channel_id: int = Field(foreign_key="channel.id")
    
    projects: List["ProjectTag"] = Relationship(back_populates="tag")

class ProjectTag(SQLModel, table=True):
    project_id: int = Field(foreign_key="project.id", primary_key=True)
    tag_id: int = Field(foreign_key="tag.id", primary_key=True)
    
    tag: Tag = Relationship(back_populates="projects")