from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel
from sqlmodel import Field, Relationship, SQLModel


class ChatGroup(SQLModel, table=True):
    __tablename__ = "chat_groups"
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspaces.id")
    name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    messages: List["ChatGroupMessage"] = Relationship(back_populates="group")

class ChatGroupMessage(SQLModel, table=True):
    __tablename__ = "chat_group_messages"
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="chat_groups.id")
    sender_id: int = Field(foreign_key="users.id")
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    group: Optional[ChatGroup] = Relationship(back_populates="messages")

class ChatProjectThread(SQLModel, table=True):
    __tablename__ = "chat_project_threads"
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    messages: List["ChatProjectMessage"] = Relationship(back_populates="thread")

class ChatProjectMessage(SQLModel, table=True):
    __tablename__ = "chat_project_messages"
    id: Optional[int] = Field(default=None, primary_key=True)
    thread_id: int = Field(foreign_key="chat_project_threads.id")
    sender_id: int = Field(foreign_key="users.id")
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    thread: Optional[ChatProjectThread] = Relationship(back_populates="messages")

class ChatTaskThread(SQLModel, table=True):
    __tablename__ = "chat_task_threads"
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="project_tasks.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    messages: List["ChatTaskMessage"] = Relationship(back_populates="thread")

class ChatTaskMessage(SQLModel, table=True):
    __tablename__ = "chat_task_messages"
    id: Optional[int] = Field(default=None, primary_key=True)
    thread_id: int = Field(foreign_key="chat_task_threads.id")
    sender_id: int = Field(foreign_key="users.id")
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    thread: Optional[ChatTaskThread] = Relationship(back_populates="messages")

class UnreadCount(SQLModel, table=True):
    __tablename__ = "unread_counts"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    thread_type: str = Field(description="Type of thread: 'group', 'project', 'task'")
    thread_id: int = Field(description="ID of the specific thread")
    unread_count: int = Field(default=0, description="Number of unread messages")
    last_read_at: datetime = Field(default_factory=datetime.utcnow, description="Timestamp when user last read the thread")
    is_read: bool = Field(default=False, description="Whether the thread has been read")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        table = True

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