from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, func, select

from src.auth.utils import get_current_user
from src.db import get_session
from src.middleware.permissions import validate_user_is_channel_manager, validate_user_is_not_collaborator
from src.project_templates.models import ProjectTemplate
from src.template_tasks.models import TemplateTask
from src.template_tasks.schemas import TemplateTaskCreate, TemplateTaskPublic, TemplateTaskUpdate
from src.users.models import User
from src.workspaceChannels.utils import validate_collaborator_exists

router = APIRouter()


@router.get("/template/{template_id}", response_model=list[TemplateTaskPublic])
def list_template_tasks(
    template_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """List all tasks for a specific template"""
    # Validate that the template exists
    template = session.get(ProjectTemplate, template_id)
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # Validate that user has permission to view this template
    if template.channel_id:
        validate_user_is_not_collaborator(current_user.id, template.channel_id, session)
    
    # Get all tasks for this template ordered by order field
    tasks = session.exec(
        select(TemplateTask).where(
            TemplateTask.template_id == template_id
        ).order_by(TemplateTask.order)
    ).all()
    
    return tasks


@router.get("/channel/{channel_id}", response_model=list[TemplateTaskPublic])
def list_template_tasks_by_channel(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """List all tasks for the default template of a specific channel"""
    # Fetch the template by channel_id
    template = session.exec(
        select(ProjectTemplate).where(
            ProjectTemplate.channel_id == channel_id
        )
    ).first()
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # Validate that user has permission to view this template
    validate_user_is_not_collaborator(current_user.id, template.channel_id, session)
    
    # Get all tasks for this template ordered by order field
    tasks = session.exec(
        select(TemplateTask).where(
            TemplateTask.template_id == template.id
        ).order_by(TemplateTask.order)
    ).all()
    
    return tasks


@router.get("/{task_id}", response_model=TemplateTaskPublic)
def get_template_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get a specific template task by ID"""
    # Get the template task
    template_task = session.get(TemplateTask, task_id)
    if not template_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template task not found"
        )
    
    # Get the template to validate permissions
    template = session.get(ProjectTemplate, template_task.template_id)
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # Validate that user has permission to view this template
    if template.channel_id:
        validate_user_is_not_collaborator(current_user.id, template.channel_id, session)
    
    return template_task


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
        validate_user_is_not_collaborator(current_user.id, template.channel_id, session)
    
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


@router.patch("/{task_id}", response_model=TemplateTaskPublic, status_code=status.HTTP_200_OK)
def update_template_task(
    task_id: int,
    task_data: TemplateTaskUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Update an existing template task"""
    # Get the template task
    template_task = session.get(TemplateTask, task_id)
    if not template_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template task not found"
        )
    
    # Get the template to validate permissions
    template = session.get(ProjectTemplate, template_task.template_id)
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # Validate that user has permission to modify this template
    if template.channel_id:
        validate_user_is_not_collaborator(current_user.id, template.channel_id, session)

    # Validate default_collaborator_id if provided
    if task_data.default_collaborator_id:
        validate_collaborator_exists(task_data.default_collaborator_id, template.channel_id, session)
        
    if task_data.order is not None:
        template_task.order = task_data.order
    
    # Update the template task fields
    if task_data.name is not None:
        template_task.name = task_data.name
    
    # Handle default_collaborator_id update/removal
    # Check if the field was explicitly provided in the request
    update_data = task_data.model_dump(exclude_unset=True)
    if 'default_collaborator_id' in update_data:
        template_task.default_collaborator_id = task_data.default_collaborator_id
    
    if task_data.auto_assign is not None:
        template_task.auto_assign = task_data.auto_assign
    
    session.add(template_task)
    session.commit()
    session.refresh(template_task)
    
    return template_task


@router.delete("/{task_id}", response_model=None, status_code=status.HTTP_204_NO_CONTENT)
def delete_template_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Delete a template task"""
    # Get the template task
    template_task = session.get(TemplateTask, task_id)
    if not template_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template task not found"
        )
    
    # Get the template to validate permissions
    template = session.get(ProjectTemplate, template_task.template_id)
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # Validate that user has permission to modify this template
    if template.channel_id:
        validate_user_is_not_collaborator(current_user.id, template.channel_id, session)
    
    # Store the order of the task to be deleted and template_id for reordering
    deleted_order = template_task.order
    template_id = template_task.template_id
    
    # Delete the template task
    session.delete(template_task)
    session.commit()
    
    # Reorder remaining tasks to fill the gap
    # Get all tasks with order greater than the deleted task's order
    remaining_tasks = session.exec(
        select(TemplateTask).where(
            TemplateTask.template_id == template_id,
            TemplateTask.order > deleted_order
        ).order_by(TemplateTask.order)
    ).all()
    
    # Update the order of each remaining task to fill the gap
    for task in remaining_tasks:
        task.order = task.order - 1
        session.add(task)
    
    session.commit()