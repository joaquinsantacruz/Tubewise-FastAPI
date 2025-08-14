from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlmodel import Session

from src.auth.utils import get_current_user
from src.db import get_session
from src.ideas.models import Idea
from src.project_tasks.models import FreestyleTaskCreate, TaskWithDetails
from src.project_tasks.utils import create_freestyle_task
from src.projects.models import (Project, ProjectDetailsWithActions,
                                 ProjectPublic, ProjectUpdate,
                                 ProjectWithDetails)
from src.projects.utils import (assign_deadline_to_tasks,
                                create_freestyle_project, filter_projects,
                                get_project_with_validation,
                                get_tasks_by_project_id,
                                project_to_details_response,
                                project_to_details_response_with_actions)
from src.users.models import User

router = APIRouter()


@router.get("/", response_model=List[ProjectDetailsWithActions], status_code=status.HTTP_200_OK)
def list_projects(
    owner_id: Optional[int] = None,
    channel_id: Optional[int] = None,
    category_id: Optional[int] = None,
    publish_date: Optional[date] = None,
    priority_id: Optional[int] = None,
    status_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    List projects with optional filters.
    """
    projects = filter_projects(session, current_user.id, owner_id, channel_id, category_id, publish_date, priority_id, status_id)
    return [project_to_details_response_with_actions(project, session) for project in projects]


@router.get("/{project_details_id}", response_model=ProjectWithDetails, status_code=status.HTTP_200_OK)
def get_project(
    project_details_id: int, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    project = get_project_with_validation(project_details_id, current_user.id, session)
    return project_to_details_response(project)


@router.patch("/{project_details_id}", response_model=ProjectPublic, status_code=status.HTTP_200_OK)
def update_project(
    project_details_id: int, 
    project_update: ProjectUpdate, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    db_project = get_project_with_validation(project_details_id, current_user.id, session)
    
    project_data = project_update.model_dump(exclude_unset=True)
    db_project.sqlmodel_update(project_data)

    if "publish_date" in project_data:
        assign_deadline_to_tasks(db_project.id, project_data["publish_date"], session)

    session.add(db_project)
    session.commit()
    session.refresh(db_project)
    return db_project


@router.delete("/{project_details_id}", response_model=None, status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_details_id: int, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    project = get_project_with_validation(project_details_id, current_user.id, session)
    idea = session.get(Idea, project.idea_id)
    session.delete(project)
    if idea:
        session.delete(idea)
    session.commit()
    return None


@router.get("/{project_id}/tasks", response_model=TaskWithDetails, status_code=status.HTTP_200_OK)
def get_tasks_by_project(
    project_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Get all tasks associated with a specific project.
    """
    tasks = get_tasks_by_project_id(project_id, session, current_user.id)
    return tasks


@router.post("/freestyleproject", response_model=ProjectPublic, status_code=status.HTTP_201_CREATED)
def create_freestyle_project_endpoint(
    task_details: FreestyleTaskCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Create a new freestyle project with a single task.
    
    Creates a new project containing one task with the details provided in the request body.
    The user must be a channel manager of the specified channel.
    
    Args:
        task_details: Details for the project and its initial task
        current_user: The authenticated user
        session: Database session
        
    Returns:
        ProjectPublic: The created project
    """
    project = create_freestyle_project(task_details, current_user.id, session)
    return project


@router.post("/{project_id}/freestyletask", response_model=ProjectPublic, status_code=status.HTTP_201_CREATED)
def create_freestyle_task_endpoint(
    project_id: int,
    task_details: FreestyleTaskCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Create a new freestyle task within an existing project.
    
    Adds a new task to the specified project. The project ID is provided as a URL parameter,
    and the task details are provided in the request body. The user must be a channel manager
    of the project's channel.
    
    Args:
        project_id: ID of the existing project (URL parameter)
        task_details: Details for the new task (request body)
        current_user: The authenticated user
        session: Database session
        
    Returns:
        ProjectPublic: The project containing the new task
        
    Raises:
        HTTPException: 404 if project not found, 403 if user not authorized
    """
    # Create the task in the existing project
    new_task = create_freestyle_task(project_id, task_details, current_user.id, session)
    
    # Return the project information
    project = session.get(Project, project_id)
    return ProjectPublic(
        id=project.id,
        idea_id=project.idea_id,
        channel_id=project.channel_id,
        created_by=project.created_by,
        status_id=project.status_id,
        template_id=project.template_id,
        created_at=project.created_at,
        publish_date=project.publish_date
    )