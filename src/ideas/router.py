from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, select

from src.auth.utils import get_current_user
from src.categories.utils import (add_or_create_category_to_idea,
                                  remove_all_categories_from_idea)
from src.chat.models import ChatProjectThread
from src.db import get_session
from src.ideas.models import Idea, IdeaState
from src.ideas.schemas import IdeaCreate, IdeaPublic, IdeaUpdate
from src.ideas.utils import (convert_idea_to_project,
                             create_idea_with_validation,
                             get_idea_with_validation, get_ideas_for_channel,
                             revert_project_to_idea, soft_delete_idea,
                             update_idea_with_validation)
from src.logging_config import get_logger
from src.project_templates.models import ProjectTemplate
from src.projects.schemas import ProjectPublic
from src.projects.utils import create_project
from src.users.models import User
from src.workspaceChannels.utils import get_workspace_id_by_workspacechannel
from src.middleware.permissions import validate_user_is_not_collaborator

router = APIRouter()
logger = get_logger(__name__)


@router.post("/", response_model=IdeaPublic, status_code=status.HTTP_201_CREATED)
def create_idea(
    idea: IdeaCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Create a new idea in a specific channel.
    User must be a channel manager.
    """
    
    validate_user_is_not_collaborator(current_user.id, idea.channel_id, session)
    
    
    # Extract idea data
    idea_data = idea.model_dump(exclude={"channel_id", "created_by", "state_id", "categories"})
    
    # Create idea with validation
    created_idea = create_idea_with_validation(
        idea_data=idea_data,
        user_id=current_user.id,
        channel_id=idea.channel_id,
        session=session
    )
    
    workspace_id = get_workspace_id_by_workspacechannel(
        channel_id=idea.channel_id,
        session=session
    )
    
    for category_name in idea.categories:
        add_or_create_category_to_idea(
            idea_id=created_idea.id,
            category_name=category_name,
            workspace_id=workspace_id,
            user_id=current_user.id,
            session=session
        )
    
    logger.info(f"Idea created with ID: {created_idea.id} by user: {current_user.id}")

    return created_idea


@router.get("/{idea_id}", response_model=IdeaPublic, status_code=status.HTTP_200_OK)
def get_idea(
    idea_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):    
    """
    Get a specific idea by ID.
    User must be a channel manager for the channel containing the idea.
    """
    idea = get_idea_with_validation(idea_id, current_user.id, session)
    return idea


@router.put("/{idea_id}", response_model=IdeaPublic, status_code=status.HTTP_200_OK)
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
    update_data = idea_update.model_dump(
    exclude_unset=True,
    exclude={"categories"}
    )

    # Update idea with validation
    updated_idea = update_idea_with_validation(
        idea_id=idea_id,
        update_data=update_data,
        user_id=current_user.id,
        session=session
    )

    if idea_update.categories:
        remove_all_categories_from_idea(idea_id, session)

        workspace_id = get_workspace_id_by_workspacechannel(idea_update.channel_id, session)

        for category_name in idea_update.categories:
            add_or_create_category_to_idea(
                idea_id=idea_id,
                category_name=category_name,
                workspace_id=workspace_id,
                user_id=current_user.id,
                session=session
            )

    return updated_idea


@router.put("/{idea_id}/convert-to-project", response_model=ProjectPublic, status_code=status.HTTP_200_OK)
def convert_to_project(
    idea_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Convert an idea to a project by setting project=True.
    User must have access to the channel containing the idea.
    """
    idea = session.get(Idea, idea_id)

    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")

    scrapped_state_id = session.exec(
        select(IdeaState.id).where(IdeaState.name == "scrapped")
    ).first()

    if not scrapped_state_id:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Scrapped state not found in database"
        )

    if idea.state_id == scrapped_state_id: 
        raise HTTPException(
            status_code=400,
            detail="Scrapped ideas cannot be converted to projects"
        )

    converted_idea = convert_idea_to_project(idea_id, current_user.id, session)

    # Fetch template associated with the channel, fallback to user's templates if none found
    template_id = session.exec(
        select(ProjectTemplate.id).where(
            ProjectTemplate.channel_id == converted_idea.channel_id,
        )
    ).first()
    
    # If no channel-specific template found, try to get user's default template
    if not template_id:
        template_id = session.exec(
            select(ProjectTemplate.id).where(
                ProjectTemplate.created_by == current_user.id,
                ProjectTemplate.channel_id.is_(None)
            )
        ).first()

    if not template_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No project template found for this channel or user"
        )

    project = create_project(converted_idea.id, converted_idea.channel_id, current_user.id, session, template_id=template_id)

    session.add(project)
    session.flush()
    session.refresh(project)
    
    project_thread = ChatProjectThread(project_id=project.id)
    session.add(project_thread)
    session.commit()
    
    return project


@router.put("/{idea_id}/undo-project-conversion", response_model=IdeaPublic, status_code=status.HTTP_200_OK)
def undo_project_conversion(
    idea_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Undo a project conversion by reverting it back to an idea.
    This will:
    1. Delete all task chat threads associated with project tasks
    2. Delete all project tasks
    3. Delete the project chat thread
    4. Delete the project record
    5. Change idea state back to 'idea'
    
    User must be a channel manager for the channel containing the idea.
    """
    try:
        reverted_idea = revert_project_to_idea(idea_id, current_user.id, session)
        logger.info(f"Project conversion undone for idea ID: {idea_id} by user: {current_user.id}")
        return reverted_idea
    except HTTPException as e:
        logger.error(f"Failed to undo project conversion for idea {idea_id}: {e.detail}")
        raise e
    except Exception as e:
        logger.error(f"Unexpected error undoing project conversion for idea {idea_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to undo project conversion"
        )
    

@router.get("/channel/{channel_id}", response_model=List[IdeaPublic])
def get_channel_ideas(
    channel_id: int,
    category: Optional[List[int]] = Query(None),
    priority: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all ideas for a specific channel.
    User must be a channel manager.
    """    
    ideas = get_ideas_for_channel(
        channel_id,
        current_user.id,
        session,
        category_ids=category,
        priority_id=priority,
    )
    return ideas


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
    
    soft_delete_idea(idea_id, current_user.id, session)
    
    return None