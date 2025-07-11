from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from src.db import get_session
from src.auth.utils import get_current_user
from src.template_tasks.models import TemplateTaskPublic, TemplateTaskCreate, TemplateTask
from src.users.models import User
from src.project_templates.models import ProjectTemplate
from src.project_templates.utils import validate_user_is_channel_manager
from src.project_templates.utils import validate_collaborator_exists
from sqlmodel import select, func


router = APIRouter()


@router.post("/", response_model=TemplateTaskPublic, status_code=status.HTTP_201_CREATED)
def create_template_task(
    task_data: TemplateTaskCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Create a new template task"""
    # Validate that the template exists
    template = session.get(ProjectTemplate, task_data.template_id)
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # Validate that user has permission to modify this template
    if template.channel_id:
        validate_user_is_channel_manager(current_user.id, template.channel_id, session)
    
    # Validate default_collaborator_id if provided
    if task_data.default_collaborator_id:
        validate_collaborator_exists(task_data.default_collaborator_id, template.channel_id, session)
    
    # Get the next order number for this template
    max_order = session.exec(
        select(func.max(TemplateTask.order)).where(TemplateTask.template_id == task_data.template_id)
    ).first()
    next_order = (max_order or 0) + 1
    
    # Create the new template task
    new_task = TemplateTask(
        name=task_data.name,
        template_id=task_data.template_id,
        default_collaborator_id=task_data.default_collaborator_id,
        auto_assign=task_data.auto_assign,
        order=next_order
    )
    
    session.add(new_task)
    session.commit()
    session.refresh(new_task)
    
    return new_task