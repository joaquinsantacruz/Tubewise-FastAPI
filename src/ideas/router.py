# filepath: c:\xampp\htdocs\Tubewise-fastapi\tubewise-backend\services\main-backend\src\ideas\router.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from typing import List, Optional
from src.db import get_session
from src.auth.utils import get_current_user
from src.users.models import User
from src.ideas.models import (
    Idea,
    IdeaCreate,
    IdeaUpdate,
    IdeaPublic,
    ProjectConversionRequest
)
from src.ideas.utils import (
    create_idea_with_validation,
    get_idea_with_validation,
    update_idea_with_validation,
    convert_idea_to_project,
    get_ideas_for_channel
)

router = APIRouter()


@router.post("/", response_model=IdeaPublic, status_code=status.HTTP_201_CREATED)
def create_idea(
    idea: IdeaCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Create a new idea in a specific channel.
    User must have access to the channel.
    """
    # Extract idea data
    idea_data = idea.model_dump(exclude={"channel_id", "user_id"})
    
    # Create idea with validation
    created_idea = create_idea_with_validation(
        idea_data=idea_data,
        user_id=current_user.id,
        channel_id=idea.channel_id,
        session=session
    )
    
    return created_idea


@router.get("/{idea_id}", response_model=IdeaPublic)
def get_idea(
    idea_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get a specific idea by ID.
    User must have access to the channel containing the idea.
    """
    idea = get_idea_with_validation(idea_id, current_user.id, session)
    return idea


@router.put("/{idea_id}", response_model=IdeaPublic)
def update_idea(
    idea_id: int,
    idea_update: IdeaUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Update an existing idea.
    User must have access to the channel containing the idea.
    """
    # Get update data, excluding None values
    update_data = idea_update.model_dump(exclude_unset=True)
    
    # Update idea with validation
    updated_idea = update_idea_with_validation(
        idea_id=idea_id,
        update_data=update_data,
        user_id=current_user.id,
        session=session
    )
    
    return updated_idea


@router.put("/{idea_id}/convert-to-project", response_model=IdeaPublic)
def convert_to_project(
    idea_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Convert an idea to a project by setting project=True.
    User must have access to the channel containing the idea.
    """
    converted_idea = convert_idea_to_project(idea_id, current_user.id, session)
    return converted_idea


@router.get("/channel/{channel_id}", response_model=List[IdeaPublic])
def get_channel_ideas(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all ideas for a specific channel.
    User must have access to the channel.
    """
    ideas = get_ideas_for_channel(channel_id, current_user.id, session)
    return ideas


@router.get("/channel/{channel_id}/projects", response_model=List[IdeaPublic])
def get_channel_projects(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all projects (ideas with project=True) for a specific channel.
    User must have access to the channel.
    """
    from sqlmodel import select
    from src.ideas.utils import validate_user_channel_access
    
    # Validate user has access to the channel
    validate_user_channel_access(current_user.id, channel_id, session)
    
    # Get all projects for the channel
    statement = select(Idea).where(
        Idea.channel_id == channel_id,
        Idea.project == True
    ).order_by(Idea.created_at.desc())
    
    projects = session.exec(statement).all()
    return list(projects)


@router.get("/user/ideas", response_model=List[IdeaPublic])
def get_user_ideas(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    projects_only: bool = False
):
    """
    Get all ideas created by the current user across all channels they have access to.
    Optionally filter to show only projects.
    """
    from sqlmodel import select
    
    statement = select(Idea).where(Idea.user_id == current_user.id)
    
    if projects_only:
        statement = statement.where(Idea.project == True)
        
    statement = statement.order_by(Idea.created_at.desc())
    
    ideas = session.exec(statement).all()
    return list(ideas)


@router.delete("/{idea_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_idea(
    idea_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Delete an idea.
    User must have access to the channel containing the idea.
    """
    # Get the idea with validation
    idea = get_idea_with_validation(idea_id, current_user.id, session)
    
    # Delete the idea
    session.delete(idea)
    session.commit()
    
    return None