from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from sqlmodel import Session
from src.db import get_session
from src.projects.models import ProjectDetail, ProjectDetailCreate, ProjectDetailUpdate
from src.projects.utils import (
    get_project_with_validation,
    filter_projects,
    mark_project_complete,
    validate_user_channel_access
)
from src.auth.utils import get_current_user
from src.users.models import User
from src.ideas.models import Idea
from datetime import date

router = APIRouter()

@router.post("/", response_model=ProjectDetail, status_code=status.HTTP_201_CREATED)
def create_project(
    project_details: ProjectDetailCreate,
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
    
    db_project_details = ProjectDetail.model_validate(project_details)
    session.add(db_project_details)
    session.commit()
    session.refresh(db_project_details)
    
    return db_project_details

@router.get("/", response_model=List[ProjectDetail])
def list_projects(
    phase: Optional[str] = None,
    tag: Optional[int] = None,
    owner_id: Optional[int] = None,
    category_id: Optional[int] = None,
    publish_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    return filter_projects(session, current_user.id, phase, tag, owner_id, category_id, publish_date)

@router.get("/{project_details_id}", response_model=ProjectDetail)
def get_project(
    project_details_id: int, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    return get_project_with_validation(project_details_id, current_user.id, session)

@router.put("/{project_details_id}", response_model=ProjectDetail)
def update_project(
    project_details_id: int, 
    project_update: ProjectDetailUpdate, 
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

@router.delete("/{project_details_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_details_id: int, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    project = get_project_with_validation(project_details_id, current_user.id, session)
    session.delete(project)
    session.commit()
    return None

@router.post("/{project_details_id}/complete", status_code=status.HTTP_200_OK)
def complete_project(
    project_details_id: int, 
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session)
):
    project = get_project_with_validation(project_details_id, current_user.id, session)
    mark_project_complete(project, session)
    return {"message": "Project marked as complete"}
