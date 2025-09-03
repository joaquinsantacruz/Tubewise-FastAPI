from datetime import datetime
from typing import List, Optional
from sqlalchemy import Column, Integer, ForeignKey
from pydantic import BaseModel
from sqlmodel import Field, Relationship, SQLModel


class ChatGroup(SQLModel, table=True):
    __tablename__ = "chat_groups"
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspaces.id")
    name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    messages: List["ChatGroupMessage"] = Relationship(
        back_populates="group",
        sa_relationship_kwargs={
            "passive_deletes": True,
            "cascade": "all, delete-orphan",
        },
    )

class ChatGroupMessage(SQLModel, table=True):
    __tablename__ = "chat_group_messages"
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("chat_groups.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    sender_id: int = Field(foreign_key="users.id")
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    group: Optional[ChatGroup] = Relationship(back_populates="messages")

class ChatProjectThread(SQLModel, table=True):
    __tablename__ = "chat_project_threads"
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)

    messages: List["ChatProjectMessage"] = Relationship(
        back_populates="thread",
        sa_relationship_kwargs={
            "passive_deletes": True,
            "cascade": "all, delete-orphan",
        },
    )

class ChatProjectMessage(SQLModel, table=True):
    __tablename__ = "chat_project_messages"
    id: Optional[int] = Field(default=None, primary_key=True)
    thread_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("chat_project_threads.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    sender_id: int = Field(foreign_key="users.id")
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    thread: Optional[ChatProjectThread] = Relationship(back_populates="messages")

class ChatTaskThread(SQLModel, table=True):
    __tablename__ = "chat_task_threads"
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("project_tasks.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)

    messages: List["ChatTaskMessage"] = Relationship(
        back_populates="thread",
        sa_relationship_kwargs={
            "passive_deletes": True,
            "cascade": "all, delete-orphan",
        },
    )

class ChatTaskMessage(SQLModel, table=True):
    __tablename__ = "chat_task_messages"
    id: Optional[int] = Field(default=None, primary_key=True)
    thread_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("chat_task_threads.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    sender_id: int = Field(foreign_key="users.id")
    content: str
    type: str = Field(default="chat")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    thread: Optional[ChatTaskThread] = Relationship(back_populates="messages")
    attachments: List["ProjectTaskAttachment"] = Relationship(
        back_populates="chat_message",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    external_links: List["ProjectTaskExternalLink"] = Relationship(
        back_populates="chat_message",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )

class UnreadCount(SQLModel, table=True):
    __tablename__ = "unread_counts"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("users.id", ondelete="CASCADE"),  # opcional: cascade al borrar user
            nullable=False,
        )
    )
    thread_type: str = Field(description="Type of thread: 'group', 'project', 'task'")
    thread_id: int = Field(description="ID of the specific thread")
    unread_count: int = Field(default=0, description="Number of unread messages")
    last_read_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when user last read the thread"
    )
    is_read: bool = Field(default=False, description="Whether the thread has been read")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# Pydantic models for API requests and responses
class UnreadCountResponse(BaseModel):
    thread_id: int
    thread_type: str
    unread_count: int
    last_read_at: datetime
    is_read: bool

class MarkReadRequest(BaseModel):
    read_until_message_id: Optional[int] = None

class MarkReadResponse(BaseModel):
    thread_id: int
    thread_type: str
    unread_count: int
    last_read_at: datetime

class UnreadCountsSummary(BaseModel):
    group_chats: List[UnreadCountResponse]
    project_threads: List[UnreadCountResponse]
    task_threads: List[UnreadCountResponse]
    total_unread: int

class WebSocketUnreadUpdate(BaseModel):
    type: str = "unread_count_update"
    thread_type: str
    thread_id: int
    unread_count: int
    user_id: int 