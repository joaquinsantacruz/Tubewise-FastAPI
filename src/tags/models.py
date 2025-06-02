from turtle import color
from sqlmodel import Field, SQLModel, Relationship
from typing import Optional, List

class TagBase(SQLModel):
    name: str = Field(index=True)
    color_code: Optional[str] = Field(default=None, max_length=7)

class Tag(TagBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    channel_id: int = Field(foreign_key="channels.id")
    
    projects: List["ProjectTag"] = Relationship(back_populates="tag")

    __tablename__ = "tags"

class TagCreate(TagBase):
    channel_id: int

class TagUpdate(SQLModel):
    name: Optional[str] = None
    color_code: Optional[str] = None

class ProjectTag(SQLModel, table=True):
    __tablename__ = "project_details_tags"

    project_detail_id: int = Field(foreign_key="project_details.id", primary_key=True)
    tag_id: int = Field(foreign_key="tags.id", primary_key=True)
    
    tag: Tag = Relationship(back_populates="projects")
    project: "ProjectDetail" = Relationship(back_populates="tags")