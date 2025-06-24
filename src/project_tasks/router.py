from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from src.db import get_session
from src.auth.utils import get_current_user
from src.project_tasks.models import ProjectTask, ProjectTaskPublic
from src.projects.models import Project
from src.users.models import User
from src.workspaceChannels.models import ChannelUser


router = APIRouter()


@router.put("/{task_id}/assign-collaborator", status_code=200, response_model=ProjectTaskPublic)
def assign_collaborator_to_task(
    task_id: int,
    assignee_id: int,
    instructions: str = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    task = session.get(ProjectTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Project task not found")
    
    project = session.get(Project, task.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    statement = select(ChannelUser).where(
        ChannelUser.user_id == assignee_id,
        ChannelUser.channel_id == project.channel_id
    )

    channel_member = session.exec(statement).first()
    if not channel_member:
        raise HTTPException(status_code=403, detail="Assignee must be a member of the project channel")
    
    task.assignee_id = assignee_id
    task.instructions = instructions if instructions else task.instructions
    session.add(task)
    session.commit()
    session.refresh(task)
    return task