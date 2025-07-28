from typing import List, Optional
from sqlmodel import Session, select
from fastapi import HTTPException, status
from src.ideas.models import Idea, IdeaState, IdeaStateEnum
from src.workspaceChannels.models import ChannelUser
from src.roles.models import Role, RoleEnum
from src.categories.utils import apply_category_filter 
from src.categories.models import IdeaCategory
from src.projects.models import Project
from src.chat.models import ChatProjectThread, ChatTaskThread
from src.project_tasks.models import ProjectTask

def check_user_is_channel_manager(user_id: int, channel_id: int, session: Session) -> bool:
    """
    Check if a user is a channel manager for a specific channel.
    
    Args:
        user_id: The ID of the user
        channel_id: The ID of the channel
        session: Database session
        
    Returns:
        bool: True if user is a channel manager, False otherwise
    """
    statement = select(ChannelUser).join(Role).where(
        ChannelUser.user_id == user_id,
        ChannelUser.channel_id == channel_id,
        Role.name == RoleEnum.channel_manager
    )
    result = session.exec(statement).first()
    return result is not None


def validate_user_is_channel_manager(user_id: int, channel_id: int, session: Session) -> None:
    """
    Validate that a user is a channel manager for a specific channel, raise exception if not.
    
    Args:
        user_id: The ID of the user
        channel_id: The ID of the channel
        session: Database session
        
    Raises:
        HTTPException: If user is not a channel manager for the channel
    """
    if not check_user_is_channel_manager(user_id, channel_id, session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only channel managers can perform this action"
        )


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


from typing import Optional, List
from sqlmodel import select

from sqlalchemy.orm import selectinload

def get_ideas_for_channel(
    channel_id: int,
    user_id: int,
    session: Session,
    category_ids: Optional[List[int]] = None,
    priority_id: Optional[int] = None
) -> List[dict]:
    """
    Get all ideas for a specific channel with categories (as strings) and user access validation.
    """
  
    validate_user_channel_access(user_id, channel_id, session)

    idea_state_id = session.exec(
        select(IdeaState.id).where(IdeaState.name == IdeaStateEnum.idea)
    ).first()

 
    statement = (
        select(Idea)
        .where(
            Idea.channel_id == channel_id,
            Idea.state_id == idea_state_id
        )
        .options(
            selectinload(Idea.idea_categories).selectinload(IdeaCategory.category)
        )
        .order_by(Idea.created_at.desc())
    )


    statement = apply_category_filter(statement, category_ids)

  
    if priority_id:
        statement = statement.where(Idea.priority_id == priority_id)

    ideas = session.exec(statement).all()

    
    result = []
    for idea in ideas:
        category_names = [
            ic.category.name for ic in idea.idea_categories if ic.category
        ]
        idea_dict = idea.model_dump()
        idea_dict["categories"] = category_names
        result.append(idea_dict)

    return result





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
        HTTPException: If user is not a channel manager
    """
    # Validate user is channel manager
    validate_user_is_channel_manager(user_id, channel_id, session)
    
    # Create the idea
    idea = Idea(**idea_data, created_by=user_id, channel_id=channel_id)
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
        HTTPException: If idea not found or user is not a channel manager
    """
    # Get the idea first to check channel access
    statement = select(Idea).where(Idea.id == idea_id)
    idea = session.exec(statement).first()
    
    if not idea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Idea not found"
        )
    
    # Validate user is channel manager
    validate_user_is_channel_manager(user_id, idea.channel_id, session)
    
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
    Convert an idea to a project by setting status=project.
    
    Args:
        idea_id: The ID of the idea to convert
        user_id: The ID of the user converting the idea
        session: Database session
        
    Returns:
        Idea: The updated idea (now a project)
        
    Raises:
        HTTPException: If idea not found, already a project, or user is not a channel manager
    """
    # Get the idea first to check channel access
    statement = select(Idea).where(Idea.id == idea_id)
    idea = session.exec(statement).first()
    
    if not idea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Idea not found"
        )
    
    # Validate user is channel manager
    validate_user_is_channel_manager(user_id, idea.channel_id, session)
    
    # Get the ID of the 'project' state from the idea_states table
    project_state_id = session.exec(
        select(IdeaState.id).where(IdeaState.name == IdeaStateEnum.project)
    ).first()

    if project_state_id is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Project state not configured in idea_states table"
        )

    # Check if already a project
    if idea.state_id == project_state_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Idea is already converted to a project"
        )
    
    # Convert to project
    idea.state_id = project_state_id
    session.add(idea)
    session.flush()
    session.refresh(idea)
    
    return idea


def soft_delete_idea(idea_id: int, user_id: int, session: Session) -> None:
    """
    Soft delete an idea by setting its state to scrapped.
    Only ideas in 'idea' state can be deleted.
    
    Args:
        idea_id: The ID of the idea to delete
        user_id: The ID of the user deleting the idea
        session: Database session
        
    Raises:
        HTTPException: If idea not found, user is not a channel manager, 
                      or idea is not in 'idea' state
    """
    # Get the idea first to check channel access
    statement = select(Idea).where(Idea.id == idea_id)
    idea = session.exec(statement).first()
    
    if not idea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Idea not found"
        )
    
    # Validate user is channel manager
    validate_user_is_channel_manager(user_id, idea.channel_id, session)

    # Get the state IDs
    idea_state_id = session.exec(
        select(IdeaState.id).where(IdeaState.name == IdeaStateEnum.idea)
    ).first()
    
    scrapped_state_id = session.exec(
        select(IdeaState.id).where(IdeaState.name == IdeaStateEnum.scrapped)
    ).first()

    if idea_state_id is None or scrapped_state_id is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Scrapped and Idea states are not configured in idea_states table"
        )

    # Check if idea is in 'idea' state
    if idea.state_id != idea_state_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only ideas in 'idea' state can be deleted. Ideas that are projects or already scrapped cannot be deleted."
        )

    # Set the state to scrapped
    idea.state_id = scrapped_state_id

    # Commit the changes
    session.add(idea)
    session.commit()
    session.refresh(idea)


def revert_project_to_idea(idea_id: int, user_id: int, session: Session) -> Idea:
    """
    Revert a project back to an idea by:
    1. Setting state back to 'idea'
    2. Deleting all task chat threads associated with project tasks
    3. Deleting all project tasks
    4. Deleting the project chat thread
    5. Deleting the associated project record
    
    Args:
        idea_id: The ID of the idea to revert
        user_id: The ID of the user reverting the project
        session: Database session
        
    Returns:
        Idea: The reverted idea
        
    Raises:
        HTTPException: If idea not found, not a project, or user is not a channel manager
    """
    # Get the idea first to check channel access
    statement = select(Idea).where(Idea.id == idea_id)
    idea = session.exec(statement).first()
    
    if not idea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Idea not found"
        )
    
    # Validate user is channel manager
    validate_user_is_channel_manager(user_id, idea.channel_id, session)
    
    # Get the ID of the 'idea' state from the idea_states table
    idea_state_id = session.exec(
        select(IdeaState.id).where(IdeaState.name == IdeaStateEnum.idea)
    ).first()

    if idea_state_id is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Idea state not configured in idea_states table"
        )

    # Check if it's actually a project
    project_state_id = session.exec(
        select(IdeaState.id).where(IdeaState.name == IdeaStateEnum.project)
    ).first()
    
    if idea.state_id != project_state_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This idea is not a project, nothing to revert"
        )
    
    # Find and delete the associated project record
    project_statement = select(Project).where(Project.idea_id == idea_id)
    project = session.exec(project_statement).first()
    
    if project:
        # Delete all task chat threads and tasks associated with this project
        task_statement = select(ProjectTask).where(ProjectTask.project_id == project.id)
        tasks = session.exec(task_statement).all()
        
        for task in tasks:
            # Delete chat thread for each task if it exists
            task_chat_thread_statement = select(ChatTaskThread).where(ChatTaskThread.task_id == task.id)
            task_chat_thread = session.exec(task_chat_thread_statement).first()
            
            if task_chat_thread:
                session.delete(task_chat_thread)
            
            # Delete the task itself
            session.delete(task)
        
        # Delete the associated project chat thread if it exists
        project_chat_thread_statement = select(ChatProjectThread).where(ChatProjectThread.project_id == project.id)
        project_chat_thread = session.exec(project_chat_thread_statement).first()
        
        if project_chat_thread:
            session.delete(project_chat_thread)
        
        # Delete the project record
        session.delete(project)
    
    # Revert the idea state back to 'idea'
    idea.state_id = idea_state_id
    session.add(idea)
    session.commit()
    session.refresh(idea)
    
    return idea