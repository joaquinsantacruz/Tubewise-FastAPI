# filepath: c:\xampp\htdocs\Tubewise-fastapi\tubewise-backend\services\main-backend\src\ideas\utils.py
from sqlmodel import Session, select
from fastapi import HTTPException, status
from typing import Optional
from src.ideas.models import Idea
from src.channels.models import ChannelUser
from src.db import get_session


def check_user_channel_access(user_id: int, channel_id: int, session: Session) -> bool:
    """
    Check if a user has access to a specific channel.
    
    Args:
        user_id: The ID of the user
        channel_id: The ID of the channel
        session: Database session
        
    Returns:
        bool: True if user has access, False otherwise
    """
    statement = select(ChannelUser).where(
        ChannelUser.user_id == user_id,
        ChannelUser.channel_id == channel_id
    )
    result = session.exec(statement).first()
    return result is not None


def validate_user_channel_access(user_id: int, channel_id: int, session: Session) -> None:
    """
    Validate that a user has access to a channel, raise exception if not.
    
    Args:
        user_id: The ID of the user
        channel_id: The ID of the channel
        session: Database session
        
    Raises:
        HTTPException: If user doesn't have access to the channel
    """
    if not check_user_channel_access(user_id, channel_id, session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User does not have access to this channel"
        )


def get_idea_with_validation(idea_id: int, user_id: int, session: Session) -> Idea:
    """
    Get an idea by ID with validation that the user has access to it.
    
    Args:
        idea_id: The ID of the idea
        user_id: The ID of the user requesting the idea
        session: Database session
        
    Returns:
        Idea: The idea object
        
    Raises:
        HTTPException: If idea not found or user doesn't have access
    """
    # Get the idea
    statement = select(Idea).where(Idea.id == idea_id)
    idea = session.exec(statement).first()
    
    if not idea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Idea not found"
        )
    
    # Check if user has access to the channel
    validate_user_channel_access(user_id, idea.channel_id, session)
    
    return idea


def get_ideas_for_channel(channel_id: int, user_id: int, session: Session) -> list[Idea]:
    """
    Get all ideas for a specific channel with user access validation.
    
    Args:
        channel_id: The ID of the channel
        user_id: The ID of the user requesting the ideas
        session: Database session
        
    Returns:
        list[Idea]: List of ideas in the channel
        
    Raises:
        HTTPException: If user doesn't have access to the channel
    """
    # Validate user has access to the channel
    validate_user_channel_access(user_id, channel_id, session)
    
    # Get all ideas for the channel
    statement = select(Idea).where(Idea.channel_id == channel_id, Idea.project == False).order_by(Idea.created_at.desc())
    ideas = session.exec(statement).all()
    
    return list(ideas)


def create_idea_with_validation(
    idea_data: dict, 
    user_id: int, 
    channel_id: int, 
    session: Session
) -> Idea:
    """
    Create a new idea with validation.
    
    Args:
        idea_data: Dictionary containing idea data
        user_id: The ID of the user creating the idea
        channel_id: The ID of the channel
        session: Database session
        
    Returns:
        Idea: The created idea
        
    Raises:
        HTTPException: If user doesn't have access to the channel
    """
    # Validate user access
    validate_user_channel_access(user_id, channel_id, session)
    
    # Create the idea
    idea = Idea(**idea_data, user_id=user_id, channel_id=channel_id)
    session.add(idea)
    session.commit()
    session.refresh(idea)
    
    return idea


def update_idea_with_validation(
    idea_id: int,
    update_data: dict,
    user_id: int,
    session: Session
) -> Idea:
    """
    Update an idea with validation.
    
    Args:
        idea_id: The ID of the idea to update
        update_data: Dictionary containing update data
        user_id: The ID of the user updating the idea
        session: Database session
        
    Returns:
        Idea: The updated idea
        
    Raises:
        HTTPException: If idea not found or user doesn't have permission
    """
    # Get the idea with validation
    idea = get_idea_with_validation(idea_id, user_id, session)
    
    # Update the idea
    for key, value in update_data.items():
        if value is not None:
            setattr(idea, key, value)
    
    session.add(idea)
    session.commit()
    session.refresh(idea)
    
    return idea


def convert_idea_to_project(idea_id: int, user_id: int, session: Session) -> Idea:
    """
    Convert an idea to a project by setting project=True.
    
    Args:
        idea_id: The ID of the idea to convert
        user_id: The ID of the user converting the idea
        session: Database session
        
    Returns:
        Idea: The updated idea (now a project)
        
    Raises:
        HTTPException: If idea not found, already a project, or user doesn't have permission
    """
    # Get the idea with validation
    idea = get_idea_with_validation(idea_id, user_id, session)
    
    # Check if already a project
    if idea.project:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Idea is already converted to a project"
        )
    
    # Convert to project
    idea.project = True
    session.add(idea)
    session.commit()
    session.refresh(idea)
    
    return idea