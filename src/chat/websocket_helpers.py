from typing import List
from sqlmodel import Session, select
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
from src.chat.models import ChatGroup, ChatProjectThread, ChatTaskThread
from src.projects.models import Project
from src.project_tasks.models import ProjectTask
from src.users.models import User


def get_chat_participants(chat_type: str, thread_id: int, session: Session) -> List[User]:
    participants = []
    
    if chat_type == "group":
        group = session.exec(select(ChatGroup).where(ChatGroup.id == thread_id)).first()
        if not group: 
            return []
        participants = session.exec(
            select(User)
            .join(ChannelUser, ChannelUser.user_id == User.id)
            .join(WorkspaceChannel, WorkspaceChannel.id == ChannelUser.channel_id)
            .where(WorkspaceChannel.workspace_id == group.workspace_id)
        ).all()
        
    elif chat_type == "project":
        thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
        if not thread:
            return []
        project = session.exec(select(Project).where(Project.id == thread.project_id)).first()
        if not project:
            return []
        participants = session.exec(
            select(User)
            .join(ChannelUser, ChannelUser.user_id == User.id)
            .where(ChannelUser.channel_id == project.channel_id)
        ).all()
        
    elif chat_type == "task":
        thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
        if not thread:
            return []
        task = session.exec(select(ProjectTask).where(ProjectTask.id == thread.task_id)).first()
        if not task:
            return []
        project = session.exec(select(Project).where(Project.id == task.project_id)).first()
        if not project:
            return []
        participants = session.exec(
            select(User)
            .join(ChannelUser, ChannelUser.user_id == User.id)
            .where(ChannelUser.channel_id == project.channel_id)
        ).all()

        if task.assignee_id:
            assignee = session.exec(select(User).where(User.id == task.assignee_id)).first()
            if assignee and assignee not in participants:
                participants.append(assignee)
                
    # Garantizar que no haya duplicados
    unique_participants = list({p.id: p for p in participants}.values())
    return unique_participants
