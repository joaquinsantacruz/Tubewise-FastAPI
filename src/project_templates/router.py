from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from src.db import get_session
from src.auth.utils import get_current_user
from src.project_templates.models import (
    ProjectTemplate, 
    ProjectTemplatePublic, 
    ProjectTemplateWithTasks, 
    ProjectTemplateCreateWithTasks,
    ProjectTemplateUpdateWithTasks,
    ProjectTemplateListItem,
    TemplateTask,
    TemplateTaskPublic
)
from src.project_templates.utils import (
    get_project_template_tasks, 
    validate_user_is_channel_manager,
    validate_channel_exists,
    create_project_template_with_tasks,
    update_project_template_with_tasks,
    delete_project_template_with_tasks,
    get_accessible_project_templates
)
from src.users.models import User


router = APIRouter()


@router.get("/", response_model=list[ProjectTemplateListItem], status_code=status.HTTP_200_OK)
def get_project_templates(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get all project templates that the current user has access to"""
    
    accessible_templates = get_accessible_project_templates(current_user.id, session)
    
    return [
        ProjectTemplateListItem(
            id=template.id,
            name=template.name
        )
        for template in accessible_templates
    ]


@router.get("/{project_template_id}", response_model=ProjectTemplatePublic, status_code=status.HTTP_200_OK)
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


@router.get("/{project_template_id}/tasks", response_model=ProjectTemplateWithTasks, status_code=status.HTTP_200_OK)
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


@router.post("/", response_model=ProjectTemplateWithTasks, status_code=status.HTTP_201_CREATED)
def create_project_template(
    template_data: ProjectTemplateCreateWithTasks,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Create a new project template with tasks (channel managers only)"""
    
    if template_data.channel_id is not None:
        validate_channel_exists(template_data.channel_id, session)
        
        validate_user_is_channel_manager(current_user.id, template_data.channel_id, session)
    
    if not template_data.task_names or len(template_data.task_names) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one task name is required"
        )
    
    clean_task_names = []
    for task_name in template_data.task_names:
        clean_name = task_name.strip()
        if not clean_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Task names cannot be empty or contain only whitespace"
            )
        clean_task_names.append(clean_name)
    
    # Create template with tasks
    template = create_project_template_with_tasks(
        template_data=template_data.model_dump(),
        task_names=clean_task_names,
        user_id=current_user.id,
        session=session
    )
    
    # Get tasks for response
    template_tasks = get_project_template_tasks(template.id, session)
    
    tasks_public = [
        TemplateTaskPublic(
            id=task.id,
            name=task.name,
            template_id=task.template_id
        )
        for task in template_tasks
    ]
    
    return ProjectTemplateWithTasks(
        id=template.id,
        name=template.name,
        channel_id=template.channel_id,
        created_by=template.created_by,
        created_at=template.created_at,
        tasks=tasks_public
    )


@router.patch("/{project_template_id}", response_model=ProjectTemplateWithTasks, status_code=status.HTTP_200_OK)
def update_project_template(
    project_template_id: int,
    template_data: ProjectTemplateUpdateWithTasks,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Update a project template and its tasks (channel managers only)"""
    # Validate template is not global (ID 1)
    if project_template_id == 1:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Global project template cannot be modified"
        )


    # Validate template exists
    template = session.get(ProjectTemplate, project_template_id)
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project template not found"
        )
    
    # Validate permissions for non-global templates
    if template.channel_id:
        validate_user_is_channel_manager(current_user.id, template.channel_id, session)
    
    # Validate task data if provided
    if template_data.tasks:
        for task_data in template_data.tasks:
            # Skip validation for tasks marked for deletion
            if task_data.delete:
                # For deletion, only require ID
                if not task_data.id:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Task ID is required for deletion"
                    )
                continue
                
            # Check for empty task names only for non-deletion tasks
            if not task_data.name or task_data.name.strip() == "":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Task names cannot be empty or contain only whitespace"
                )
            
            # If task has ID, verify it belongs to this template
            if task_data.id:
                existing_task = session.get(TemplateTask, task_data.id)
                if not existing_task or existing_task.template_id != project_template_id:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Task with ID {task_data.id} does not belong to this template"
                    )
    
    # Update template with tasks
    updated_template = update_project_template_with_tasks(
        template_id=project_template_id,
        template_data=template_data.model_dump(exclude_unset=True),
        user_id=current_user.id,
        session=session
    )
    
    # Get updated tasks for response
    template_tasks = get_project_template_tasks(updated_template.id, session)
    
    tasks_public = [
        TemplateTaskPublic(
            id=task.id,
            name=task.name,
            template_id=task.template_id
        )
        for task in template_tasks
    ]
    
    return ProjectTemplateWithTasks(
        id=updated_template.id,
        name=updated_template.name,
        channel_id=updated_template.channel_id,
        created_by=updated_template.created_by,
        created_at=updated_template.created_at,
        tasks=tasks_public
    )


@router.delete("/{project_template_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project_template(
    project_template_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Delete a project template and all its associated tasks (channel managers only)"""
    
    # Delete template with all validations
    delete_project_template_with_tasks(
        template_id=project_template_id,
        user_id=current_user.id,
        session=session
    )
    
    # Return 204 No Content (successful deletion)


