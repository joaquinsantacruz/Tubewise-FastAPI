from fastapi import APIRouter, Depends, status
from typing import List, Optional
from sqlmodel import Session, select
from datetime import date
from src.project_tasks.models import TaskWithDetails, ProjectTask
from src.db import get_session
from src.projects.models import ProjectDetailsWithActions, ProjectUpdate, ProjectPublic, ProjectWithDetails, Project
from src.projects.utils import (
    get_project_with_validation,
    filter_projects,
    get_tasks_by_project_id,
    get_tasks_by_project_id_for_collaborators,
    mark_project_complete,
    project_to_details_response,
    project_to_details_response_with_actions
)
from src.auth.utils import get_current_user
from src.users.models import User
from src.ideas.models import Idea

router = APIRouter()


@router.get("/", response_model=List[ProjectDetailsWithActions], status_code=status.HTTP_200_OK)
def list_projects(
    phase: Optional[str] = None,
    owner_id: Optional[int] = None,
    channel_id: Optional[int] = None,
    category_id: Optional[int] = None,
    publish_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    projects = filter_projects(session, current_user.id, phase, owner_id, channel_id, category_id, publish_date)
    return [project_to_details_response_with_actions(project, session) for project in projects]


@router.get("/collaborators", response_model=dict, status_code=status.HTTP_200_OK)
def get_projects_with_tasks_and_users(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all projects where the current user is assigned as a collaborator in any task.
    """
    project_ids_query = select(ProjectTask.project_id).where(
        ProjectTask.assignee_id == current_user.id
    ).distinct()
    
    project_ids = session.exec(project_ids_query).all()
    
    if not project_ids:
        return {"projects": []}
    
    projects_query = select(Project).where(Project.id.in_(project_ids))
    projects = session.exec(projects_query).all()
    
    project_details = []
    
    for project in projects:
        tasks = get_tasks_by_project_id_for_collaborators(project.id, session, current_user.id)
        
        project_dict = {
            "id": project.id,
            "idea_id": project.idea_id,
            "channel_id": project.channel_id,
            "created_by": project.created_by,
            "status_id": project.status_id,
            "template_id": project.template_id,
            "created_at": project.created_at,
            "publish_date": project.publish_date,
            "tasks": tasks
        }

        project_details.append(project_dict)

    return {"projects": project_details}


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


@router.patch("/{project_details_id}/complete", response_model=ProjectPublic, status_code=status.HTTP_200_OK)
def complete_project(
    project_details_id: int, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    project = get_project_with_validation(project_details_id, current_user.id, session)
    mark_project_complete(project, session)
    session.refresh(project)
    return project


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