from sqlmodel import SQLModel, Field
from typing import Optional, List
from sqlmodel import Relationship
from datetime import datetime

class IdeaCategoryLink(SQLModel, table=True):
    category_id: int = Field(foreign_key="category.id", primary_key=True)
    idea_id: int = Field(foreign_key="videoidea.id", primary_key=True)

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)


class Category(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    name: str
    channel_id: int = Field(foreign_key="channel.id")

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    ideas: List["VideoIdea"] = Relationship(
        back_populates="categories", link_model=IdeaCategoryLink
    )

    class Config:
        table_name = "category"
