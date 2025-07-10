from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import Session, select
from typing import List, Optional
from datetime import datetime
from src.db import get_session
from src.auth.utils import get_current_user
from src.users.models import User
from src.chat.models import (
    ChatGroup, ChatGroupMessage, ChatDMThread, ChatDMMessage,
    ChatProjectThread, ChatProjectMessage, ChatTaskThread, ChatTaskMessage
)
from pydantic import BaseModel

router = APIRouter(tags=["chat"])

# Request/Response Models
class ChatGroupCreate(BaseModel):
    name: str
    workspace_id: int

class ChatGroupResponse(BaseModel):
    id: int
    name: str
    workspace_id: int
    created_at: datetime

class ChatMessageCreate(BaseModel):
    content: str

class ChatMessageResponse(BaseModel):
    id: int
    sender_id: int
    content: str
    created_at: datetime

class DMThreadCreate(BaseModel):
    user2_id: int
    workspace_id: int

class DMThreadResponse(BaseModel):
    id: int
    user1_id: int
    user2_id: int
    workspace_id: int
    created_at: datetime

# Group Chat Endpoints
@router.get("/workspaces/{workspace_id}/groups", response_model=List[ChatGroupResponse])
def list_group_chats(
    workspace_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List all group chats in a workspace"""
    statement = select(ChatGroup).where(ChatGroup.workspace_id == workspace_id)
    groups = session.exec(statement).all()
    return groups

@router.post("/workspaces/{workspace_id}/groups", response_model=ChatGroupResponse, status_code=status.HTTP_201_CREATED)
def create_group_chat(
    workspace_id: int,
    group_data: ChatGroupCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Create a new group chat"""
    new_group = ChatGroup(
        name=group_data.name,
        workspace_id=workspace_id
    )
    session.add(new_group)
    session.commit()
    session.refresh(new_group)
    return new_group

@router.get("/groups/{group_id}/messages", response_model=List[ChatMessageResponse])
def list_group_messages(
    group_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List messages in a group chat (paginated)"""
    offset = (page - 1) * limit
    statement = (
        select(ChatGroupMessage)
        .where(ChatGroupMessage.group_id == group_id)
        .order_by(ChatGroupMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    messages = session.exec(statement).all()
    return messages

@router.post("/groups/{group_id}/messages", response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED)
def send_group_message(
    group_id: int,
    message_data: ChatMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Send a message to a group chat"""
    new_message = ChatGroupMessage(
        group_id=group_id,
        sender_id=current_user.id,
        content=message_data.content
    )
    session.add(new_message)
    session.commit()
    session.refresh(new_message)
    return new_message

# Direct Messages (DMs) Endpoints
@router.get("/workspaces/{workspace_id}/dm-threads", response_model=List[DMThreadResponse])
def list_dm_threads(
    workspace_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List DM threads for a user in a workspace"""
    statement = select(ChatDMThread).where(
        (ChatDMThread.workspace_id == workspace_id) &
        ((ChatDMThread.user1_id == current_user.id) | (ChatDMThread.user2_id == current_user.id))
    )
    threads = session.exec(statement).all()
    return threads

@router.post("/workspaces/{workspace_id}/dm-threads", response_model=DMThreadResponse, status_code=status.HTTP_201_CREATED)
def create_dm_thread(
    workspace_id: int,
    thread_data: DMThreadCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Create a new DM thread"""
    # Check if thread already exists
    existing_thread = session.exec(
        select(ChatDMThread).where(
            (ChatDMThread.workspace_id == workspace_id) &
            ((ChatDMThread.user1_id == current_user.id) & (ChatDMThread.user2_id == thread_data.user2_id)) |
            ((ChatDMThread.user1_id == thread_data.user2_id) & (ChatDMThread.user2_id == current_user.id))
        )
    ).first()
    
    if existing_thread:
        return existing_thread
    
    new_thread = ChatDMThread(
        workspace_id=workspace_id,
        user1_id=current_user.id,
        user2_id=thread_data.user2_id
    )
    session.add(new_thread)
    session.commit()
    session.refresh(new_thread)
    return new_thread

@router.get("/dm-threads/{thread_id}/messages", response_model=List[ChatMessageResponse])
def list_dm_messages(
    thread_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List messages in a DM thread (paginated)"""
    # Verify user has access to this thread
    thread = session.exec(select(ChatDMThread).where(ChatDMThread.id == thread_id)).first()
    if not thread or (thread.user1_id != current_user.id and thread.user2_id != current_user.id):
        raise HTTPException(status_code=403, detail="Access denied to this DM thread")
    
    offset = (page - 1) * limit
    statement = (
        select(ChatDMMessage)
        .where(ChatDMMessage.thread_id == thread_id)
        .order_by(ChatDMMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    messages = session.exec(statement).all()
    return messages

@router.post("/dm-threads/{thread_id}/messages", response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED)
def send_dm(
    thread_id: int,
    message_data: ChatMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Send a DM"""
    # Verify user has access to this thread
    thread = session.exec(select(ChatDMThread).where(ChatDMThread.id == thread_id)).first()
    if not thread or (thread.user1_id != current_user.id and thread.user2_id != current_user.id):
        raise HTTPException(status_code=403, detail="Access denied to this DM thread")
    
    new_message = ChatDMMessage(
        thread_id=thread_id,
        sender_id=current_user.id,
        content=message_data.content
    )
    session.add(new_message)
    session.commit()
    session.refresh(new_message)
    return new_message

# Project Chat Endpoints
@router.get("/projects/{project_id}/thread", response_model=Optional[ChatProjectThread])
def get_project_thread(
    project_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get project chat thread"""
    thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.project_id == project_id)).first()
    return thread

@router.post("/projects/{project_id}/thread", response_model=ChatProjectThread, status_code=status.HTTP_201_CREATED)
def create_project_thread(
    project_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Create a new project chat thread"""
    # Check if thread already exists
    existing_thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.project_id == project_id)).first()
    if existing_thread:
        return existing_thread
    
    new_thread = ChatProjectThread(project_id=project_id)
    session.add(new_thread)
    session.commit()
    session.refresh(new_thread)
    return new_thread

@router.get("/project-threads/{thread_id}/messages", response_model=List[ChatMessageResponse])
def list_project_messages(
    thread_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List messages in a project chat (paginated)"""
    offset = (page - 1) * limit
    statement = (
        select(ChatProjectMessage)
        .where(ChatProjectMessage.thread_id == thread_id)
        .order_by(ChatProjectMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    messages = session.exec(statement).all()
    return messages

@router.post("/project-threads/{thread_id}/messages", response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED)
def send_project_message(
    thread_id: int,
    message_data: ChatMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Send a message to a project chat"""
    new_message = ChatProjectMessage(
        thread_id=thread_id,
        sender_id=current_user.id,
        content=message_data.content
    )
    session.add(new_message)
    session.commit()
    session.refresh(new_message)
    return new_message

# Task Chat Endpoints
@router.get("/tasks/{task_id}/thread", response_model=Optional[ChatTaskThread])
def get_task_thread(
    task_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get task chat thread"""
    thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.task_id == task_id)).first()
    return thread

@router.post("/tasks/{task_id}/thread", response_model=ChatTaskThread, status_code=status.HTTP_201_CREATED)
def create_task_thread(
    task_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Create a new task chat thread"""
    # Check if thread already exists
    existing_thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.task_id == task_id)).first()
    if existing_thread:
        return existing_thread
    
    new_thread = ChatTaskThread(task_id=task_id)
    session.add(new_thread)
    session.commit()
    session.refresh(new_thread)
    return new_thread

@router.get("/task-threads/{thread_id}/messages", response_model=List[ChatMessageResponse])
def list_task_messages(
    thread_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List messages in a task chat (paginated)"""
    offset = (page - 1) * limit
    statement = (
        select(ChatTaskMessage)
        .where(ChatTaskMessage.thread_id == thread_id)
        .order_by(ChatTaskMessage.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    messages = session.exec(statement).all()
    return messages

@router.post("/task-threads/{thread_id}/messages", response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED)
def send_task_message(
    thread_id: int,
    message_data: ChatMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Send a message to a task chat"""
    new_message = ChatTaskMessage(
        thread_id=thread_id,
        sender_id=current_user.id,
        content=message_data.content
    )
    session.add(new_message)
    session.commit()
    session.refresh(new_message)
    return new_message 