from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from src.db import get_session
from src.auth.utils import get_current_user
from src.project_templates.models import ProjectTemplate, ProjectTemplatePublic, ProjectTemplateWithTasks, TemplateTaskPublic
from src.project_templates.utils import get_project_template_tasks, validate_user_is_channel_manager
from src.users.models import User


router = APIRouter()


@router.get("/{project_template_id}", status_code=200, response_model=ProjectTemplatePublic)
def get_project_template(
    project_template_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get a specific project template by ID"""
    project_template = session.get(ProjectTemplate, project_template_id)
    if not project_template:
        raise HTTPException(status_code=404, detail="Project template not found")
    
    if project_template_id != 1:  
        validate_user_is_channel_manager(current_user.id, project_template.channel_id, session)
    
    return project_template

@router.get("/{project_template_id}/tasks", status_code=200, response_model=ProjectTemplateWithTasks)
def get_project_template_with_tasks(
    project_template_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get a project template with its tasks"""
    project_template = session.get(ProjectTemplate, project_template_id)
    if not project_template:
        raise HTTPException(status_code=404, detail="Project template not found")
    
    if project_template_id != 1:  
        validate_user_is_channel_manager(current_user.id, project_template.channel_id, session)

    template_tasks = get_project_template_tasks(project_template_id, session)
    
    tasks_public = [
        TemplateTaskPublic(
            id=task.id,
            name=task.name,
            template_id=task.template_id
        )
        for task in template_tasks
    ]
    
    return ProjectTemplateWithTasks(
        id=project_template.id,
        name=project_template.name,
        channel_id=project_template.channel_id,
        created_by=project_template.created_by,
        created_at=project_template.created_at,
        tasks=tasks_public
    )