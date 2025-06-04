from typing import List, TYPE_CHECKING
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from src.ideas.models import Idea
    from src.channels.models import Channel

class IdeaCategories(SQLModel, table=True):
    __tablename__ = "idea_categories"

    idea_id: int = Field(foreign_key="ideas.id", primary_key=True)
    category_id: int = Field(foreign_key="categories.id", primary_key=True)


class CategoryBase(SQLModel):
    name: str
    color_code: str

class Category(CategoryBase, table=True):
    id: int = Field(default=None, primary_key=True)
    channel_id: int = Field(foreign_key="channels.id")

    channel: "Channel" = Relationship(back_populates="categories")
    ideas: List["Idea"] = Relationship(back_populates="categories", link_model=IdeaCategories)

    __tablename__ = "categories"

class CategoryCreate(CategoryBase):
    channel_id: int

class CategoryUpdate(SQLModel):
    name: str | None = None
    color_code: str | None = None
    idea_id: int | None = None
    channel_id: int | None = None

class CategoryPublic(SQLModel):
    id: int
    name: str
    color_code: str
    channel_id: int