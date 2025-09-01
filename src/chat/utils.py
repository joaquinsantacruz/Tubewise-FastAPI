from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlmodel import Session, select

from src.chat.models import (ChatGroup, ChatGroupMessage, ChatProjectMessage,
                             ChatProjectThread, ChatTaskMessage,
                             ChatTaskThread, UnreadCount)
from src.logging_config import get_logger
from src.project_tasks.models import ProjectTask
from src.projects.models import Project
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel


def get_or_create_thread(session: Session, task_id: int) -> ChatTaskThread:
    thread = session.exec(
        select(ChatTaskThread).where(ChatTaskThread.task_id == task_id)
    ).first()

    if not thread:
        thread = ChatTaskThread(task_id=task_id)
        session.add(thread)
        session.commit()
        session.refresh(thread)

    return thread


def create_message(
    session: Session,
    sender_id: int,
    message: str,
    type: str = "chat",
    task_id: int | None = None,
) -> ChatTaskMessage:
    """
    Crea un mensaje genérico de chat asociado a un thread (y opcionalmente a una task).
    type puede ser: "chat", "delivery", "request_modification", "approval".
    """
    
    if not task_id:
        raise ValueError("task_id needed")
    
    thread = get_or_create_thread(session, task_id)
    
    db_message = ChatTaskMessage(
        thread_id=thread.id,
        sender_id=sender_id,
        content=message,
        type=type,
        task_id=task_id,
        created_at=datetime.now(timezone.utc),
    )
    session.add(db_message)
    session.commit()
    session.refresh(db_message)
    return db_message


def get_message_with_id(
    session: Session,
    message_id: int
) -> ChatTaskMessage | None:
    """Obtiene un mensaje por su ID."""
    return session.get(ChatTaskMessage, message_id)


def get_last_message_by_type(
    session: Session,
    task_id: int,
    type: str
) -> ChatTaskMessage | None:
    """Obtiene el último mensaje de cierto tipo para una tarea."""
    return (
        session.exec(
            select(ChatTaskMessage)
            .join(ChatTaskThread)
            .where(ChatTaskThread.task_id == task_id, ChatTaskMessage.type == type)
            .order_by(ChatTaskMessage.created_at.desc())
        )
        .first()
    )

# Wrappers específicos (simples alias con type predefinido)
def create_delivery_message(session: Session, sender_id: int, message: str, task_id: int) -> ChatTaskMessage:
    return create_message(session, sender_id, message, "delivery", task_id)


def create_request_modification_message(session: Session, sender_id: int, message: str, task_id: int) -> ChatTaskMessage:
    return create_message(session, sender_id, message, "request_modification", task_id)


def create_approval_message(session: Session, sender_id: int, message: str = "Approved", task_id: int | None = None) -> ChatTaskMessage:
    return create_message(session, sender_id, message, "approval", task_id)


def create_chat_message(session: Session, sender_id: int, message: str, task_id: int | None = None) -> ChatTaskMessage:
    return create_message(session, sender_id, message, "chat", task_id)

def calculate_unread_count_for_user(
    session: Session,
    user_id: int,
    thread_type: str,
    thread_id: int
) -> int:
    """
    Calculate unread message count for a specific user and thread.
    Excludes messages sent by the user themselves.
    """
    # Get the last read timestamp for this user and thread
    unread_record = session.exec(
        select(UnreadCount).where(
            (UnreadCount.user_id == user_id) &
            (UnreadCount.thread_type == thread_type) &
            (UnreadCount.thread_id == thread_id)
        )
    ).first()
    
    last_read_at = unread_record.last_read_at if unread_record else datetime.min
    
    # Count unread messages based on thread type
    if thread_type == "group":
        messages = session.exec(
            select(ChatGroupMessage).where(
                (ChatGroupMessage.group_id == thread_id) &
                (ChatGroupMessage.created_at > last_read_at) &
                (ChatGroupMessage.sender_id != user_id)
            )
        ).all()
        count = len(messages)
    elif thread_type == "project":
        messages = session.exec(
            select(ChatProjectMessage).where(
                (ChatProjectMessage.thread_id == thread_id) &
                (ChatProjectMessage.created_at > last_read_at) &
                (ChatProjectMessage.sender_id != user_id)
            )
        ).all()
        count = len(messages)
    elif thread_type == "task":
        messages = session.exec(
            select(ChatTaskMessage).where(
                (ChatTaskMessage.thread_id == thread_id) &
                (ChatTaskMessage.created_at > last_read_at) &
                (ChatTaskMessage.sender_id != user_id)
            )
        ).all()
        count = len(messages)
    else:
        count = 0
    
    return count

def update_unread_count_for_user(
    session: Session,
    user_id: int,
    thread_type: str,
    thread_id: int,
    unread_count: int,
    is_read: bool = False
) -> UnreadCount:
    """
    Update or create unread count record for a user and thread.
    """
    # Try to find existing record
    unread_record = session.exec(
        select(UnreadCount).where(
            (UnreadCount.user_id == user_id) &
            (UnreadCount.thread_type == thread_type) &
            (UnreadCount.thread_id == thread_id)
        )
    ).first()
    
    if unread_record:
        # Update existing record
        unread_record.unread_count = unread_count
        unread_record.is_read = is_read
        unread_record.updated_at = datetime.utcnow()
        if is_read:
            unread_record.last_read_at = datetime.utcnow()
    else:
        # Create new record
        unread_record = UnreadCount(
            user_id=user_id,
            thread_type=thread_type,
            thread_id=thread_id,
            unread_count=unread_count,
            is_read=is_read,
            last_read_at=datetime.utcnow() if is_read else datetime.min
        )
        session.add(unread_record)
    
    session.commit()
    session.refresh(unread_record)
    return unread_record

def get_all_unread_counts_for_user(
    session: Session,
    user_id: int
) -> Dict[str, Any]:
    """
    Get all unread counts for a user across all thread types.
    """
    # Get unread counts for group chats
    group_chats = session.exec(
        select(UnreadCount).where(
            (UnreadCount.user_id == user_id) &
            (UnreadCount.thread_type == "group") &
            (UnreadCount.unread_count > 0)
        )
    ).all()
    
    # Get unread counts for project threads
    project_threads = session.exec(
        select(UnreadCount).where(
            (UnreadCount.user_id == user_id) &
            (UnreadCount.thread_type == "project") &
            (UnreadCount.unread_count > 0)
        )
    ).all()
    
    # Get unread counts for task threads
    task_threads = session.exec(
        select(UnreadCount).where(
            (UnreadCount.user_id == user_id) &
            (UnreadCount.thread_type == "task") &
            (UnreadCount.unread_count > 0)
        )
    ).all()
    
    # Calculate total unread count
    total_unread = sum(uc.unread_count for uc in group_chats + project_threads + task_threads)
    
    return {
        "group_chats": group_chats,
        "project_threads": project_threads,
        "task_threads": task_threads,
        "total_unread": total_unread
    }

def mark_thread_as_read(
    session: Session,
    user_id: int,
    thread_type: str,
    thread_id: int,
    read_until_message_id: Optional[int] = None
) -> UnreadCount:
    """
    Mark a thread as read for a user.
    """
    # Update the unread count record
    unread_record = update_unread_count_for_user(
        session=session,
        user_id=user_id,
        thread_type=thread_type,
        thread_id=thread_id,
        unread_count=0,
        is_read=True
    )
    
    return unread_record

def increment_unread_count_for_thread_participants(
    session: Session,
    thread_type: str,
    thread_id: int,
    sender_id: int,
    exclude_user_ids: Optional[List[int]] = None
) -> List[UnreadCount]:
    """
    Increment unread count for all participants in a thread except the sender.
    """
    if exclude_user_ids is None:
        exclude_user_ids = []
    
    # Get all participants for this thread
    participants = get_thread_participants(session, thread_type, thread_id)
    
    updated_records = []
    
    for participant_id in participants:
        if participant_id != sender_id and participant_id not in exclude_user_ids:
            # Recalculate the total unread count after the new message was saved
            # This ensures we get the correct count including the new message
            total_unread_count = calculate_unread_count_for_user(
                session, participant_id, thread_type, thread_id
            )
            
            # Update the unread count with the recalculated total
            unread_record = update_unread_count_for_user(
                session=session,
                user_id=participant_id,
                thread_type=thread_type,
                thread_id=thread_id,
                unread_count=total_unread_count,
                is_read=False
            )
            
            updated_records.append(unread_record)
    
    return updated_records

def get_workspace_users(session: Session, workspace_id: int) -> List[int]:
    """
    Get all user IDs who have access to a workspace (are members of any channel in the workspace).
    """
    # Get all channels in the workspace
    workspace_channels = session.exec(
        select(WorkspaceChannel.id)
        .where(WorkspaceChannel.workspace_id == workspace_id)
    ).all()
    
    if not workspace_channels:
        return []
    
    channel_ids = [wc for wc in workspace_channels]  # wc is already an int
    
    # Get all users who are members of any channel in this workspace
    channel_users = session.exec(
        select(ChannelUser.user_id).distinct()
        .where(ChannelUser.channel_id.in_(channel_ids))
    ).all()
    
    return [cu for cu in channel_users]  # cu is already an int

def get_thread_participants(
    session: Session,
    thread_type: str,
    thread_id: int
) -> List[int]:
    """
    Get all participant user IDs for a specific thread using existing access control logic.
    """
    participants = []
    
    if thread_type == "group":
        # Get all users in the workspace who have access to group chats
        group = session.exec(select(ChatGroup).where(ChatGroup.id == thread_id)).first()
        if group:
            # For group chats, all users in the workspace have access
            # Get all users who are members of any channel in this workspace
            # Get all workspace channels first
            workspace_channels = session.exec(
                select(WorkspaceChannel.id)
                .where(WorkspaceChannel.workspace_id == group.workspace_id)
            ).all()
            
            if workspace_channels:
                channel_ids = [wc for wc in workspace_channels]  # wc is already an int
                channel_users = session.exec(
                    select(ChannelUser.user_id).distinct()
                    .where(ChannelUser.channel_id.in_(channel_ids))
                ).all()
                participants = [cu for cu in channel_users]  # cu is already an int
            else:
                # Fallback: get all users who are in any channel
                all_channel_users = session.exec(
                    select(ChannelUser.user_id).distinct()
                ).all()
                participants = [cu for cu in all_channel_users]  # cu is already an int
    
    elif thread_type == "project":
        # Get all users with access to the project's channel
        thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
        if thread:
            project = session.exec(select(Project).where(Project.id == thread.project_id)).first()
            if project:
                # Get all users who have access to the project's channel
                channel_users = session.exec(
                    select(ChannelUser.user_id)
                    .where(ChannelUser.channel_id == project.channel_id)
                ).all()
                participants = [cu for cu in channel_users]  # cu is already an int
    
    elif thread_type == "task":
        # Get task assignee and all users with access to the project's channel
        thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
        if thread:
            task = session.exec(select(ProjectTask).where(ProjectTask.id == thread.task_id)).first()
            if task:
                project = session.exec(select(Project).where(Project.id == task.project_id)).first()
                if project:
                    # Get all users who have access to the project's channel
                    channel_users = session.exec(
                        select(ChannelUser.user_id)
                        .where(ChannelUser.channel_id == project.channel_id)
                    ).all()
                    participants = [cu for cu in channel_users]  # cu is already an int
                    
                    # Add task assignee if not already included
                    if task.assignee_id and task.assignee_id not in participants:
                        participants.append(task.assignee_id)
    
    # Add debugging log
    logger = get_logger(__name__)
    logger.info(f"Found {len(participants)} participants for {thread_type} thread {thread_id}: {participants}")
    
    return participants