from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship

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

class ChatDMThread(SQLModel, table=True):
    __tablename__ = "chat_dm_threads"
    id: Optional[int] = Field(default=None, primary_key=True)
    workspace_id: int = Field(foreign_key="workspaces.id")
    user1_id: int = Field(foreign_key="users.id")
    user2_id: int = Field(foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    messages: List["ChatDMMessage"] = Relationship(back_populates="thread")

class ChatDMMessage(SQLModel, table=True):
    __tablename__ = "chat_dm_messages"
    id: Optional[int] = Field(default=None, primary_key=True)
    thread_id: int = Field(foreign_key="chat_dm_threads.id")
    sender_id: int = Field(foreign_key="users.id")
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    thread: Optional[ChatDMThread] = Relationship(back_populates="messages")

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