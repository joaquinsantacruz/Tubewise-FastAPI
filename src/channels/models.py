from datetime import datetime, timezone
from typing import List, Optional
from sqlmodel import Field, SQLModel, Relationship
from src.users.models import User


class ChannelUser(SQLModel, table=True):
    """Many-to-many relationship table between channels and users"""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    channel_id: int = Field(foreign_key="channels.id", index=True)
    creator: bool = Field(default=False)
    joined_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Relationships
    user: User = Relationship(back_populates="channels_link")
    channel: "Channel" = Relationship(back_populates="users_link")

    __tablename__ = "channel_users"


class ChannelUserCreate(SQLModel):
    """Schema to add a user to a channel"""
    user_id: int
    channel_id: int
    role: bool = False


class ChannelUserPublic(SQLModel):
    """Schema to present public information of a user in a channel"""
    id: int
    user_id: int
    channel_id: int
    creator: bool = False
    joined_at: datetime


class ChannelBase(SQLModel):
    """Base model for channels"""
    name: str
    logo: Optional[str] = None


class Channel(ChannelBase, table=True):
    """Model for channels"""
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),
                              sa_column_kwargs={"onupdate": lambda: datetime.now(timezone.utc)})
    
    # Relationships
    users_link: List[ChannelUser] = Relationship(back_populates="channel")
    categories: List["Category"] = Relationship(back_populates="channel")

    __tablename__ = "channels"


class ChannelCreate(ChannelBase):
    """Schema for creating a channel"""
    pass


class ChannelUpdate(SQLModel):
    """Schema for updating a channel"""
    name: Optional[str] = None
    description: Optional[str] = None
    thumbnail: Optional[str] = None
    is_public: Optional[bool] = None


class ChannelPublic(ChannelBase):
    """Schema to present public information of a channel"""
    id: int
    created_at: datetime