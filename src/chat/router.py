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
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
from src.projects.models import Project
from src.project_tasks.models import ProjectTask
from src.projects.utils import check_user_is_channel_manager
from src.ideas.models import Idea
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

# Enhanced response models with user details
class ChatMessageWithUserResponse(BaseModel):
    id: int
    sender_id: int
    content: str
    created_at: datetime
    sender_name: str
    sender_profile_picture: Optional[str] = None

class DMThreadCreate(BaseModel):
    user2_id: int
    workspace_id: int

class DMThreadResponse(BaseModel):
    id: int
    user1_id: int
    user2_id: int
    workspace_id: int
    created_at: datetime

# Enhanced DM thread response with other user's details
class DMThreadWithUserResponse(BaseModel):
    id: int
    workspace_id: int
    created_at: datetime
    other_user_id: int
    other_user_name: str
    other_user_profile_picture: Optional[str] = None

class ProjectThreadResponse(BaseModel):
    id: int
    project_id: int
    created_at: datetime

# Enhanced project thread response with project details
class ProjectThreadWithDetailsResponse(BaseModel):
    id: int
    project_id: int
    created_at: datetime
    project_title: str

class TaskThreadResponse(BaseModel):
    id: int
    task_id: int
    created_at: datetime

# Helper functions for access control
def check_user_channel_access(user_id: int, channel_id: int, session: Session) -> bool:
    """Check if a user has access to a specific channel."""
    stmt = select(ChannelUser).where(
        ChannelUser.user_id == user_id, 
        ChannelUser.channel_id == channel_id
    )
    return session.exec(stmt).first() is not None

def get_user_channels(user_id: int, session: Session) -> List[int]:
    """Get all channel IDs that a user has access to."""
    stmt = select(ChannelUser.channel_id).where(ChannelUser.user_id == user_id)
    return [row for row in session.exec(stmt).all()]

def check_user_is_task_assignee(user_id: int, task_id: int, session: Session) -> bool:
    """Check if a user is assigned to a specific task."""
    task = session.exec(select(ProjectTask).where(ProjectTask.id == task_id)).first()
    return task and task.assignee_id == user_id



# Group Chat Endpoints
@router.get("/workspaces/{workspace_id}/groups", response_model=List[ChatGroupResponse])
def list_group_chats(
    workspace_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List all group chats in a workspace - accessible by all users"""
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
    """Create a new group chat - only channel managers can create"""
    # Check if user is a channel manager in any channel in this workspace
    workspace_channels = session.exec(
        select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)
    ).all()
    
    is_manager = False
    for channel in workspace_channels:
        if check_user_is_channel_manager(current_user.id, channel.id, session):
            is_manager = True
            break
    
    if not is_manager:
        raise HTTPException(status_code=403, detail="Only channel managers can create group chats")
    
    new_group = ChatGroup(
        name=group_data.name,
        workspace_id=workspace_id
    )
    session.add(new_group)
    session.commit()
    session.refresh(new_group)
    return new_group

@router.delete("/workspaces/{workspace_id}/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group_chat(
    workspace_id: int,
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Delete a group chat - only channel managers can delete"""
    # Get the group chat
    group = session.exec(select(ChatGroup).where(
        (ChatGroup.id == group_id) & (ChatGroup.workspace_id == workspace_id)
    )).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group chat not found")
    
    # Check if user is a channel manager in any channel in this workspace
    workspace_channels = session.exec(
        select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)
    ).all()
    
    is_manager = False
    for channel in workspace_channels:
        if check_user_is_channel_manager(current_user.id, channel.id, session):
            is_manager = True
            break
    
    if not is_manager:
        raise HTTPException(status_code=403, detail="Only channel managers can delete group chats")
    
    session.delete(group)
    session.commit()
    return None

@router.get("/workspaces/{workspace_id}/groups/{group_id}/messages", response_model=List[ChatMessageWithUserResponse])
def list_group_messages(
    workspace_id: int,
    group_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List messages in a group chat (paginated) - accessible by all users"""
    # Get the group chat
    group = session.exec(select(ChatGroup).where(
        (ChatGroup.id == group_id) & (ChatGroup.workspace_id == workspace_id)
    )).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group chat not found")
    
    offset = (page - 1) * limit
    # Join with user data to get sender information
    statement = (
        select(ChatGroupMessage, User.name, User.profile_picture)
        .join(User, ChatGroupMessage.sender_id == User.id)
        .where(ChatGroupMessage.group_id == group_id)
        .order_by(ChatGroupMessage.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    results = session.exec(statement).all()
    
    # Convert to response format
    messages = []
    for message, sender_name, sender_profile_picture in results:
        messages.append(ChatMessageWithUserResponse(
            id=message.id,
            sender_id=message.sender_id,
            content=message.content,
            created_at=message.created_at,
            sender_name=sender_name,
            sender_profile_picture=sender_profile_picture
        ))
    
    return messages

@router.post("/workspaces/{workspace_id}/groups/{group_id}/messages", response_model=ChatMessageWithUserResponse, status_code=status.HTTP_201_CREATED)
def send_group_message(
    workspace_id: int,
    group_id: int,
    message_data: ChatMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Send a message to a group chat - accessible by all users"""
    # Get the group chat
    group = session.exec(select(ChatGroup).where(
        (ChatGroup.id == group_id) & (ChatGroup.workspace_id == workspace_id)
    )).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group chat not found")
    
    new_message = ChatGroupMessage(
        group_id=group_id,
        sender_id=current_user.id,
        content=message_data.content
    )
    session.add(new_message)
    session.commit()
    session.refresh(new_message)
    
    # Return with user details
    return ChatMessageWithUserResponse(
        id=new_message.id,
        sender_id=new_message.sender_id,
        content=new_message.content,
        created_at=new_message.created_at,
        sender_name=current_user.name,
        sender_profile_picture=current_user.profile_picture
    )

# Direct Messages (DMs) Endpoints - Only for channel managers
@router.get("/workspaces/{workspace_id}/dms", response_model=List[DMThreadWithUserResponse])
def list_dm_threads(
    workspace_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List DM threads for a user in a workspace - only channel managers"""
    # Check if user is a channel manager in any channel in this workspace
    workspace_channels = session.exec(
        select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)
    ).all()
    
    is_manager = False
    for channel in workspace_channels:
        if check_user_is_channel_manager(current_user.id, channel.id, session):
            is_manager = True
            break
    
    if not is_manager:
        raise HTTPException(status_code=403, detail="Only channel managers can access DM threads")
    
    # Get DM threads where user is a participant
    statement = select(ChatDMThread).where(
        (ChatDMThread.workspace_id == workspace_id) &
        ((ChatDMThread.user1_id == current_user.id) | (ChatDMThread.user2_id == current_user.id))
    )
    threads = session.exec(statement).all()
    
    # Convert to response format
    dm_threads_with_user = []
    for thread in threads:
        # Determine which user is the other user (not the current user)
        other_user_id = thread.user1_id if thread.user2_id == current_user.id else thread.user2_id
        other_user = session.exec(select(User).where(User.id == other_user_id)).first()
        
        dm_threads_with_user.append(DMThreadWithUserResponse(
            id=thread.id,
            workspace_id=thread.workspace_id,
            created_at=thread.created_at,
            other_user_id=other_user_id,
            other_user_name=other_user.name,
            other_user_profile_picture=other_user.profile_picture
        ))
    
    return dm_threads_with_user

@router.get("/workspaces/{workspace_id}/dms/{thread_id}", response_model=DMThreadWithUserResponse)
def get_dm_thread(
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get a specific DM thread with other user's details - only thread participants"""
    # Get the DM thread
    thread = session.exec(select(ChatDMThread).where(
        (ChatDMThread.id == thread_id) & 
        (ChatDMThread.workspace_id == workspace_id) &
        ((ChatDMThread.user1_id == current_user.id) | (ChatDMThread.user2_id == current_user.id))
    )).first()
    if not thread:
        raise HTTPException(status_code=404, detail="DM thread not found")
    
    # Determine which user is the other user (not the current user)
    other_user_id = thread.user1_id if thread.user2_id == current_user.id else thread.user2_id
    other_user = session.exec(select(User).where(User.id == other_user_id)).first()
    
    return DMThreadWithUserResponse(
        id=thread.id,
        workspace_id=thread.workspace_id,
        created_at=thread.created_at,
        other_user_id=other_user_id,
        other_user_name=other_user.name,
        other_user_profile_picture=other_user.profile_picture
    )

@router.post("/workspaces/{workspace_id}/dms", response_model=DMThreadResponse, status_code=status.HTTP_201_CREATED)
def create_dm_thread(
    workspace_id: int,
    thread_data: DMThreadCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Create a new DM thread - only channel managers can create"""
    # Check if user is a channel manager in any channel in this workspace
    workspace_channels = session.exec(
        select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)
    ).all()
    
    is_manager = False
    for channel in workspace_channels:
        if check_user_is_channel_manager(current_user.id, channel.id, session):
            is_manager = True
            break
    
    if not is_manager:
        raise HTTPException(status_code=403, detail="Only channel managers can create DM threads")
    
    # Check if thread already exists
    existing_thread = session.exec(select(ChatDMThread).where(
        (ChatDMThread.workspace_id == workspace_id) &
        (
            ((ChatDMThread.user1_id == current_user.id) & (ChatDMThread.user2_id == thread_data.user2_id)) |
            ((ChatDMThread.user1_id == thread_data.user2_id) & (ChatDMThread.user2_id == current_user.id))
        )
    )).first()
    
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

@router.delete("/workspaces/{workspace_id}/dms/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dm_thread(
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Delete a DM thread - only participants can delete"""
    # Get the DM thread
    thread = session.exec(select(ChatDMThread).where(
        (ChatDMThread.id == thread_id) & 
        (ChatDMThread.workspace_id == workspace_id) &
        ((ChatDMThread.user1_id == current_user.id) | (ChatDMThread.user2_id == current_user.id))
    )).first()
    if not thread:
        raise HTTPException(status_code=404, detail="DM thread not found")
    
    session.delete(thread)
    session.commit()
    return None

@router.get("/workspaces/{workspace_id}/dms/{thread_id}/messages", response_model=List[ChatMessageWithUserResponse])
def list_dm_messages(
    workspace_id: int,
    thread_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List messages in a DM thread (paginated) - only thread participants"""
    # Verify user has access to this thread
    thread = session.exec(select(ChatDMThread).where(
        (ChatDMThread.id == thread_id) & 
        (ChatDMThread.workspace_id == workspace_id) &
        ((ChatDMThread.user1_id == current_user.id) | (ChatDMThread.user2_id == current_user.id))
    )).first()
    if not thread:
        raise HTTPException(status_code=403, detail="Access denied to this DM thread")
    
    offset = (page - 1) * limit
    # Join with user data to get sender information
    statement = (
        select(ChatDMMessage, User.name, User.profile_picture)
        .join(User, ChatDMMessage.sender_id == User.id)
        .where(ChatDMMessage.thread_id == thread_id)
        .order_by(ChatDMMessage.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    results = session.exec(statement).all()
    
    # Convert to response format
    messages = []
    for message, sender_name, sender_profile_picture in results:
        messages.append(ChatMessageWithUserResponse(
            id=message.id,
            sender_id=message.sender_id,
            content=message.content,
            created_at=message.created_at,
            sender_name=sender_name,
            sender_profile_picture=sender_profile_picture
        ))
    
    return messages

@router.post("/workspaces/{workspace_id}/dms/{thread_id}/messages", response_model=ChatMessageWithUserResponse, status_code=status.HTTP_201_CREATED)
def send_dm(
    workspace_id: int,
    thread_id: int,
    message_data: ChatMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Send a message to a DM thread - only thread participants"""
    # Verify user has access to this thread
    thread = session.exec(select(ChatDMThread).where(
        (ChatDMThread.id == thread_id) & 
        (ChatDMThread.workspace_id == workspace_id) &
        ((ChatDMThread.user1_id == current_user.id) | (ChatDMThread.user2_id == current_user.id))
    )).first()
    if not thread:
        raise HTTPException(status_code=403, detail="Access denied to this DM thread")
    
    new_message = ChatDMMessage(
        thread_id=thread_id,
        sender_id=current_user.id,
        content=message_data.content
    )
    session.add(new_message)
    session.commit()
    session.refresh(new_message)
    
    # Return with user details
    return ChatMessageWithUserResponse(
        id=new_message.id,
        sender_id=new_message.sender_id,
        content=new_message.content,
        created_at=new_message.created_at,
        sender_name=current_user.name,
        sender_profile_picture=current_user.profile_picture
    )

# Project Chat Endpoints
@router.get("/workspaces/{workspace_id}/projects", response_model=List[ProjectThreadWithDetailsResponse])
def list_project_threads(
    workspace_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List project chat threads for projects from channels the user has access to"""
    # Get user's channels
    user_channels = get_user_channels(current_user.id, session)
    
    # Get projects in user's channels
    projects = session.exec(
        select(Project).where(Project.channel_id.in_(user_channels))
    ).all()
    
    project_ids = [p.id for p in projects]
    
    if not project_ids:
        return []
    
    # Get project threads for these projects
    threads = session.exec(
        select(ChatProjectThread).where(ChatProjectThread.project_id.in_(project_ids))
    ).all()
    
    project_threads_with_details = []
    for thread in threads:
        # Get project details with status relationship
        project = session.exec(
            select(Project)
            .where(Project.id == thread.project_id)
        ).first()
        
        if project:
            # Get project title from the idea relationship
            idea = session.exec(
                select(Idea).where(Idea.id == project.idea_id)
            ).first()
            
            project_threads_with_details.append(ProjectThreadWithDetailsResponse(
                id=thread.id,
                project_id=thread.project_id,
                created_at=thread.created_at,
                project_title=idea.title if idea else "Unknown Project"
            ))
    
    return project_threads_with_details

@router.get("/workspaces/{workspace_id}/projects/{project_id}/thread", response_model=Optional[ProjectThreadWithDetailsResponse])
def get_project_thread(
    workspace_id: int,
    project_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get project chat thread with details - accessible by channel members"""
    # Get the project
    project = session.exec(select(Project).where(Project.id == project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to the project's channel
    if not check_user_channel_access(current_user.id, project.channel_id, session):
        raise HTTPException(status_code=403, detail="Access denied to this project")
    
    thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.project_id == project_id)).first()
    if not thread:
        return None
    
    # Get project title from the idea relationship
    idea = session.exec(
        select(Idea).where(Idea.id == project.idea_id)
    ).first()
    
    return ProjectThreadWithDetailsResponse(
        id=thread.id,
        project_id=thread.project_id,
        created_at=thread.created_at,
        project_title=idea.title if idea else "Unknown Project"
    )

@router.post("/workspaces/{workspace_id}/projects/{project_id}/thread", response_model=ChatProjectThread, status_code=status.HTTP_201_CREATED)
def create_project_thread(
    workspace_id: int,
    project_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Create a project chat thread - accessible by channel members"""
    # Get the project
    project = session.exec(select(Project).where(Project.id == project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to the project's channel
    if not check_user_channel_access(current_user.id, project.channel_id, session):
        raise HTTPException(status_code=403, detail="Access denied to this project")
    
    # Check if thread already exists
    existing_thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.project_id == project_id)).first()
    if existing_thread:
        raise HTTPException(status_code=400, detail="Project thread already exists")
    
    new_thread = ChatProjectThread(project_id=project_id)
    session.add(new_thread)
    session.commit()
    session.refresh(new_thread)
    return new_thread

@router.delete("/workspaces/{workspace_id}/projects/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project_thread(
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Delete a project chat thread - accessible by channel managers"""
    # Get the thread and project
    thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Project thread not found")
    
    project = session.exec(select(Project).where(Project.id == thread.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user is a channel manager for this project's channel
    if not check_user_is_channel_manager(current_user.id, project.channel_id, session):
        raise HTTPException(status_code=403, detail="Only channel managers can delete project threads")
    
    session.delete(thread)
    session.commit()
    return None

@router.get("/workspaces/{workspace_id}/projects/{thread_id}/messages", response_model=List[ChatMessageWithUserResponse])
def list_project_messages(
    workspace_id: int,
    thread_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List messages in a project chat (paginated) - accessible by channel members"""
    # Get the thread and project
    thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Project thread not found")
    
    project = session.exec(select(Project).where(Project.id == thread.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to the project's channel
    if not check_user_channel_access(current_user.id, project.channel_id, session):
        raise HTTPException(status_code=403, detail="Access denied to this project chat")
    
    offset = (page - 1) * limit
    # Join with user data to get sender information
    statement = (
        select(ChatProjectMessage, User.name, User.profile_picture)
        .join(User, ChatProjectMessage.sender_id == User.id)
        .where(ChatProjectMessage.thread_id == thread_id)
        .order_by(ChatProjectMessage.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    results = session.exec(statement).all()
    
    # Convert to response format
    messages = []
    for message, sender_name, sender_profile_picture in results:
        messages.append(ChatMessageWithUserResponse(
            id=message.id,
            sender_id=message.sender_id,
            content=message.content,
            created_at=message.created_at,
            sender_name=sender_name,
            sender_profile_picture=sender_profile_picture
        ))
    
    return messages

@router.post("/workspaces/{workspace_id}/projects/{thread_id}/messages", response_model=ChatMessageWithUserResponse, status_code=status.HTTP_201_CREATED)
def send_project_message(
    workspace_id: int,
    thread_id: int,
    message_data: ChatMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Send a message to a project chat - accessible by channel members"""
    # Get the thread and project
    thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Project thread not found")
    
    project = session.exec(select(Project).where(Project.id == thread.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to the project's channel
    if not check_user_channel_access(current_user.id, project.channel_id, session):
        raise HTTPException(status_code=403, detail="Access denied to this project chat")
    
    new_message = ChatProjectMessage(
        thread_id=thread_id,
        sender_id=current_user.id,
        content=message_data.content
    )
    session.add(new_message)
    session.commit()
    session.refresh(new_message)
    
    # Return with user details
    return ChatMessageWithUserResponse(
        id=new_message.id,
        sender_id=new_message.sender_id,
        content=new_message.content,
        created_at=new_message.created_at,
        sender_name=current_user.name,
        sender_profile_picture=current_user.profile_picture
    )

# Task Chat Endpoints
@router.get("/workspaces/{workspace_id}/tasks", response_model=List[TaskThreadResponse])
def list_task_threads(
    workspace_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List task chat threads for tasks in projects from channels the user has access to or tasks they are assigned to"""
    # Get user's channels
    user_channels = get_user_channels(current_user.id, session)
    
    # Get projects in user's channels
    projects = session.exec(
        select(Project).where(Project.channel_id.in_(user_channels))
    ).all()
    
    project_ids = [p.id for p in projects]
    
    # Get tasks in these projects OR tasks assigned to the user
    task_query = select(ProjectTask).where(
        (ProjectTask.project_id.in_(project_ids)) | (ProjectTask.assignee_id == current_user.id)
    )
    tasks = session.exec(task_query).all()
    
    task_ids = [t.id for t in tasks]
    
    if not task_ids:
        return []
    
    # Get task threads for these tasks
    threads = session.exec(
        select(ChatTaskThread).where(ChatTaskThread.task_id.in_(task_ids))
    ).all()
    
    return threads

@router.get("/workspaces/{workspace_id}/tasks/{task_id}/thread", response_model=Optional[ChatTaskThread])
def get_task_thread(
    workspace_id: int,
    task_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get task chat thread - accessible by channel members or task assignee"""
    # Get the task and project
    task = session.exec(select(ProjectTask).where(ProjectTask.id == task_id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.exec(select(Project).where(Project.id == task.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to the project's channel OR is the task assignee
    has_channel_access = check_user_channel_access(current_user.id, project.channel_id, session)
    is_assignee = task.assignee_id == current_user.id
    
    if not has_channel_access and not is_assignee:
        raise HTTPException(status_code=403, detail="Access denied to this task")
    
    thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.task_id == task_id)).first()
    return thread

@router.post("/workspaces/{workspace_id}/tasks/{task_id}/thread", response_model=ChatTaskThread, status_code=status.HTTP_201_CREATED)
def create_task_thread(
    workspace_id: int,
    task_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Create a task chat thread - accessible by channel members or task assignee"""
    # Get the task and project
    task = session.exec(select(ProjectTask).where(ProjectTask.id == task_id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.exec(select(Project).where(Project.id == task.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to the project's channel OR is the task assignee
    has_channel_access = check_user_channel_access(current_user.id, project.channel_id, session)
    is_assignee = task.assignee_id == current_user.id
    
    if not has_channel_access and not is_assignee:
        raise HTTPException(status_code=403, detail="Access denied to this task")
    
    # Check if thread already exists
    existing_thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.task_id == task_id)).first()
    if existing_thread:
        raise HTTPException(status_code=400, detail="Task thread already exists")
    
    new_thread = ChatTaskThread(task_id=task_id)
    session.add(new_thread)
    session.commit()
    session.refresh(new_thread)
    return new_thread

@router.delete("/workspaces/{workspace_id}/tasks/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_thread(
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Delete a task chat thread - accessible by channel managers or task assignee"""
    # Get the thread and task
    thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Task thread not found")
    
    task = session.exec(select(ProjectTask).where(ProjectTask.id == thread.task_id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.exec(select(Project).where(Project.id == task.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user is a channel manager for this project's channel OR is the task assignee
    is_manager = check_user_is_channel_manager(current_user.id, project.channel_id, session)
    is_assignee = task.assignee_id == current_user.id
    
    if not is_manager and not is_assignee:
        raise HTTPException(status_code=403, detail="Access denied to delete this task thread")
    
    session.delete(thread)
    session.commit()
    return None

@router.get("/workspaces/{workspace_id}/tasks/{thread_id}/messages", response_model=List[ChatMessageWithUserResponse])
def list_task_messages(
    workspace_id: int,
    thread_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List messages in a task chat (paginated) - accessible by channel members or task assignee"""
    # Get the thread and task
    thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Task thread not found")
    
    task = session.exec(select(ProjectTask).where(ProjectTask.id == thread.task_id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.exec(select(Project).where(Project.id == task.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to the project's channel OR is the task assignee
    has_channel_access = check_user_channel_access(current_user.id, project.channel_id, session)
    is_assignee = task.assignee_id == current_user.id
    
    if not has_channel_access and not is_assignee:
        raise HTTPException(status_code=403, detail="Access denied to this task chat")
    
    offset = (page - 1) * limit
    # Join with user data to get sender information
    statement = (
        select(ChatTaskMessage, User.name, User.profile_picture)
        .join(User, ChatTaskMessage.sender_id == User.id)
        .where(ChatTaskMessage.thread_id == thread_id)
        .order_by(ChatTaskMessage.created_at.asc())
        .offset(offset)
        .limit(limit)
    )
    results = session.exec(statement).all()
    
    # Convert to response format
    messages = []
    for message, sender_name, sender_profile_picture in results:
        messages.append(ChatMessageWithUserResponse(
            id=message.id,
            sender_id=message.sender_id,
            content=message.content,
            created_at=message.created_at,
            sender_name=sender_name,
            sender_profile_picture=sender_profile_picture
        ))
    
    return messages

@router.post("/workspaces/{workspace_id}/tasks/{thread_id}/messages", response_model=ChatMessageWithUserResponse, status_code=status.HTTP_201_CREATED)
def send_task_message(
    workspace_id: int,
    thread_id: int,
    message_data: ChatMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Send a message to a task chat - accessible by channel members or task assignee"""
    # Get the thread and task
    thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Task thread not found")
    
    task = session.exec(select(ProjectTask).where(ProjectTask.id == thread.task_id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.exec(select(Project).where(Project.id == task.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to the project's channel OR is the task assignee
    has_channel_access = check_user_channel_access(current_user.id, project.channel_id, session)
    is_assignee = task.assignee_id == current_user.id
    
    if not has_channel_access and not is_assignee:
        raise HTTPException(status_code=403, detail="Access denied to this task chat")
    
    new_message = ChatTaskMessage(
        thread_id=thread_id,
        sender_id=current_user.id,
        content=message_data.content
    )
    session.add(new_message)
    session.commit()
    session.refresh(new_message)
    
    # Return with user details
    return ChatMessageWithUserResponse(
        id=new_message.id,
        sender_id=new_message.sender_id,
        content=new_message.content,
        created_at=new_message.created_at,
        sender_name=current_user.name,
        sender_profile_picture=current_user.profile_picture
    ) 