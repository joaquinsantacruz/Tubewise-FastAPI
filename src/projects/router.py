from fastapi import File
from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from typing import List, Optional
from sqlmodel import Session
from datetime import date

from src.db import get_session
from src.projects.models import Project, ProjectCreate, ProjectUpdate, ProjectPublic, ProjectWithDetails
from src.projects.utils import (
    get_project_with_validation,
    filter_projects,
    mark_project_complete,
    validate_user_channel_access,
    project_to_details_response
)
from src.auth.utils import get_current_user
from src.users.models import User
from src.ideas.models import Idea

router = APIRouter()

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=ProjectPublic)
def create_project(
    project_details: ProjectCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Create a new project details entry for an previously existing idea.
    User must have access to the channel.
    """
    
    idea = session.get(Idea, project_details.idea_id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    validate_user_channel_access(current_user.id, idea.channel_id, session)
    
    # Create project with created_by field set to current user
    project_data = project_details.model_dump()
    project_data["created_by"] = current_user.id
    
    db_project_details = Project.model_validate(project_data)
    session.add(db_project_details)
    session.commit()
    session.refresh(db_project_details)
    
    return db_project_details

@router.get("/", status_code=status.HTTP_200_OK)
def list_projects(
    phase: Optional[str] = None,
    owner_id: Optional[int] = None,
    category_id: Optional[int] = None,
    publish_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    projects = filter_projects(session, current_user.id, phase, owner_id, category_id, publish_date)
    return [project_to_details_response(project) for project in projects]

@router.get("/{project_details_id}", status_code=status.HTTP_200_OK)
def get_project(
    project_details_id: int, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    project = get_project_with_validation(project_details_id, current_user.id, session)
    return project_to_details_response(project)

@router.put("/{project_details_id}", status_code=status.HTTP_200_OK, response_model=ProjectPublic)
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

@router.delete("/{project_details_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None)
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

@router.post("/{project_details_id}/complete", status_code=status.HTTP_200_OK, response_model=ProjectPublic)
def complete_project(
    project_details_id: int, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    project = get_project_with_validation(project_details_id, current_user.id, session)
    mark_project_complete(project, session)
    session.refresh(project)
    return project