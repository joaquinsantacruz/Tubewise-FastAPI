from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlmodel import Session, select

from src.auth.utils import get_current_user
from src.chat.models import (ChatGroup, ChatGroupMessage, ChatProjectMessage,
                             ChatProjectThread, ChatTaskMessage,
                             ChatTaskThread, MarkReadRequest, MarkReadResponse,
                             UnreadCount, UnreadCountResponse,
                             UnreadCountsSummary)
from src.chat.utils import get_or_create_thread

from src.db import get_session
from src.ideas.models import Idea
from src.project_tasks.models import ProjectTask
from src.projects.models import Project
from src.projects.utils import check_user_is_channel_manager, check_user_is_not_collaborator
from src.chat.permissions import check_user_channel_access
from src.chat.unread import (
    calculate_unread_count_for_user,
    get_all_unread_counts_for_user,
    mark_thread_as_read
)
from src.chat.utils import get_or_create_thread

from src.users.models import User
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel

router = APIRouter(tags=["chat"])

# Request/Response Models
class ChatGroupUpdate(BaseModel):
    name: Optional[str] = None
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
    type: Optional[str]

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
    type: Optional[str] = None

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
        if check_user_is_not_collaborator(current_user.id, channel.id, session):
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

@router.patch("/workspaces/{workspace_id}/groups/{group_id}", response_model=ChatGroupResponse)
def update_group(
    workspace_id: int,
    group_id: int,
    update_group: ChatGroupUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    group = session.exec(select(ChatGroup).where(
        (ChatGroup.id == group_id) & (ChatGroup.workspace_id == workspace_id)
    )).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group chat not found")
    
   
    if update_group.name is not None:
        group.name = update_group.name
    
    session.add(group)
    session.commit()
    session.refresh(group)
    
    return group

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
        if check_user_is_not_collaborator(current_user.id, channel.id, session):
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
    if not check_user_is_not_collaborator(current_user.id, project.channel_id, session):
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

@router.get("/workspaces/{workspace_id}/tasks/{task_id}/thread", response_model=ChatTaskThread)
def get_task_thread(
    workspace_id: int,
    task_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get or create task chat thread - accessible by channel members or task assignee"""
    task = session.exec(select(ProjectTask).where(ProjectTask.id == task_id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    project = session.exec(select(Project).where(Project.id == task.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    has_channel_access = check_user_channel_access(current_user.id, project.channel_id, session)
    is_assignee = task.assignee_id == current_user.id
    
    if not has_channel_access and not is_assignee:
        raise HTTPException(status_code=403, detail="Access denied to this task")
    
   
    thread = get_or_create_thread(session, task_id)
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
    is_manager = check_user_is_not_collaborator(current_user.id, project.channel_id, session)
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
            sender_profile_picture=sender_profile_picture,
            type=message.type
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
        content=message_data.content,
        type=message_data.type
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

# Unread Count Endpoints
@router.get("/unread-counts", response_model=UnreadCountsSummary)
def get_all_unread_counts(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get all unread counts for the current user across all thread types.
    
    @route GET /unread-counts
    @param {Session} session - Database session.
    @param {User} current_user - Authenticated user.
    @returns {UnreadCountsSummary} - Summary of unread counts for all thread types.
    """
    unread_data = get_all_unread_counts_for_user(session, current_user.id)
    
    # Convert to response format
    group_chats = [
        UnreadCountResponse(
            thread_id=uc.thread_id,
            thread_type=uc.thread_type,
            unread_count=uc.unread_count,
            last_read_at=uc.last_read_at,
            is_read=uc.is_read
        ) for uc in unread_data["group_chats"]
    ]
    
    project_threads = [
        UnreadCountResponse(
            thread_id=uc.thread_id,
            thread_type=uc.thread_type,
            unread_count=uc.unread_count,
            last_read_at=uc.last_read_at,
            is_read=uc.is_read
        ) for uc in unread_data["project_threads"]
    ]
    
    task_threads = [
        UnreadCountResponse(
            thread_id=uc.thread_id,
            thread_type=uc.thread_type,
            unread_count=uc.unread_count,
            last_read_at=uc.last_read_at,
            is_read=uc.is_read
        ) for uc in unread_data["task_threads"]
    ]
    
    return UnreadCountsSummary(
        group_chats=group_chats,
        project_threads=project_threads,
        task_threads=task_threads,
        total_unread=unread_data["total_unread"]
    )

@router.get("/{thread_type}/{thread_id}/unread-count", response_model=UnreadCountResponse)
def get_thread_unread_count(
    thread_type: str,
    thread_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Get unread count for a specific thread.
    
    @route GET /{thread_type}/{thread_id}/unread-count
    @param {str} thread_type - Type of thread: 'group', 'project', 'task'.
    @param {int} thread_id - ID of the specific thread.
    @param {Session} session - Database session.
    @param {User} current_user - Authenticated user.
    @returns {UnreadCountResponse} - Unread count information for the thread.
    @throws {400} - If thread_type is invalid.
    @throws {404} - If thread is not found or user has no access.
    """
    if thread_type not in ["group", "project", "task"]:
        raise HTTPException(status_code=400, detail="Invalid thread type")
    
    # Check if user has access to this thread
    if thread_type == "group":
        # Check if group exists and user has access
        group = session.exec(select(ChatGroup).where(ChatGroup.id == thread_id)).first()
        if not group:
            raise HTTPException(status_code=404, detail="Group chat not found")
        # Add access control logic here based on your group membership system
    
    elif thread_type == "project":
        # Check if project thread exists and user has access
        thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
        if not thread:
            raise HTTPException(status_code=404, detail="Project thread not found")
        # Add access control logic here based on your project access system
    
    elif thread_type == "task":
        # Check if task thread exists and user has access
        thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
        if not thread:
            raise HTTPException(status_code=404, detail="Task thread not found")
        # Add access control logic here based on your task assignment system
    
    # Get unread count
    unread_count = calculate_unread_count_for_user(session, current_user.id, thread_type, thread_id)
    
    # Get or create unread record
    unread_record = session.exec(
        select(UnreadCount).where(
            (UnreadCount.user_id == current_user.id) &
            (UnreadCount.thread_type == thread_type) &
            (UnreadCount.thread_id == thread_id)
        )
    ).first()
    
    if not unread_record:
        # Create a new record if it doesn't exist
        unread_record = UnreadCount(
            user_id=current_user.id,
            thread_type=thread_type,
            thread_id=thread_id,
            unread_count=unread_count,
            is_read=unread_count == 0,
            last_read_at=datetime.utcnow() if unread_count == 0 else datetime.min
        )
        session.add(unread_record)
        session.commit()
        session.refresh(unread_record)
    
    return UnreadCountResponse(
        thread_id=thread_id,
        thread_type=thread_type,
        unread_count=unread_count,
        last_read_at=unread_record.last_read_at,
        is_read=unread_record.is_read
    )

@router.post("/{thread_type}/{thread_id}/mark-read", response_model=MarkReadResponse)
def mark_thread_as_read_endpoint(
    thread_type: str,
    thread_id: int,
    request: MarkReadRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Mark a thread as read for the current user.
    
    @route POST /{thread_type}/{thread_id}/mark-read
    @param {str} thread_type - Type of thread: 'group', 'project', 'task'.
    @param {int} thread_id - ID of the specific thread.
    @param {MarkReadRequest} request - Request body with optional read_until_message_id.
    @param {Session} session - Database session.
    @param {User} current_user - Authenticated user.
    @returns {MarkReadResponse} - Updated unread count information.
    @throws {400} - If thread_type is invalid.
    @throws {404} - If thread is not found or user has no access.
    """
    if thread_type not in ["group", "project", "task"]:
        raise HTTPException(status_code=400, detail="Invalid thread type")
    
    # Check if user has access to this thread (same logic as above)
    if thread_type == "group":
        group = session.exec(select(ChatGroup).where(ChatGroup.id == thread_id)).first()
        if not group:
            raise HTTPException(status_code=404, detail="Group chat not found")
    
    elif thread_type == "project":
        thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
        if not thread:
            raise HTTPException(status_code=404, detail="Project thread not found")
    
    elif thread_type == "task":
        thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
        if not thread:
            raise HTTPException(status_code=404, detail="Task thread not found")
    
    # Mark thread as read
    unread_record = mark_thread_as_read(
        session=session,
        user_id=current_user.id,
        thread_type=thread_type,
        thread_id=thread_id,
        read_until_message_id=request.read_until_message_id
    )
    
    return MarkReadResponse(
        thread_id=thread_id,
        thread_type=thread_type,
        unread_count=0,
        last_read_at=unread_record.last_read_at
    )

@router.post("/mark-all-read", response_model=UnreadCountsSummary)
def mark_all_threads_as_read(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Mark all threads as read for the current user.
    
    @route POST /mark-all-read
    @param {Session} session - Database session.
    @param {User} current_user - Authenticated user.
    @returns {UnreadCountsSummary} - Updated unread counts summary (all should be 0).
    """
    # Get all unread records for the user
    unread_records = session.exec(
        select(UnreadCount).where(
            (UnreadCount.user_id == current_user.id) &
            (UnreadCount.unread_count > 0)
        )
    ).all()
    
    # Mark all as read
    for unread_record in unread_records:
        unread_record.unread_count = 0
        unread_record.is_read = True
        unread_record.last_read_at = datetime.utcnow()
        unread_record.updated_at = datetime.utcnow()
    
    session.commit()
    
    # Return updated unread counts (should all be 0)
    unread_data = get_all_unread_counts_for_user(session, current_user.id)
    
    # Convert to response format
    group_chats = [
        UnreadCountResponse(
            thread_id=uc.thread_id,
            thread_type=uc.thread_type,
            unread_count=uc.unread_count,
            last_read_at=uc.last_read_at,
            is_read=uc.is_read
        ) for uc in unread_data["group_chats"]
    ]
    
    project_threads = [
        UnreadCountResponse(
            thread_id=uc.thread_id,
            thread_type=uc.thread_type,
            unread_count=uc.unread_count,
            last_read_at=uc.last_read_at,
            is_read=uc.is_read
        ) for uc in unread_data["project_threads"]
    ]
    
    task_threads = [
        UnreadCountResponse(
            thread_id=uc.thread_id,
            thread_type=uc.thread_type,
            unread_count=uc.unread_count,
            last_read_at=uc.last_read_at,
            is_read=uc.is_read
        ) for uc in unread_data["task_threads"]
    ]
    
    return UnreadCountsSummary(
        group_chats=group_chats,
        project_threads=project_threads,
        task_threads=task_threads,
        total_unread=unread_data["total_unread"]
    ) 