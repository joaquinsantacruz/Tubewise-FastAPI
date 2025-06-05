from sqlmodel import Session, select
from fastapi import HTTPException, status
from typing import Optional, List
from src.categories.models import IdeaCategory
from src.projects.models import Project, ProjectStatus, ProjectStatusEnum
from src.workspaceChannels.models import ChannelUser
from src.ideas.models import Idea
from datetime import date

# from src.steps.models import Step, ProjectDetailStep, StepStatus  # Commented out - not in MVP schema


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
    stmt = select(ChannelUser).where(
        ChannelUser.user_id == user_id, 
        ChannelUser.channel_id == channel_id
    )
    return session.exec(stmt).first() is not None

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

def get_project_with_validation(project_id: int, user_id: int, session: Session) -> Project:
    """
    Get a project by ID with validation that the user has access to it.

    Args:
        project_id: The ID of the project
        user_id: The ID of the user requesting the project
        session: Database session
    
    Returns:
        Project: The project details object with related data populated
    
    Raises:
        HTTPException: If project not found or user doesn't have access
    """
    from sqlmodel import select
    from src.ideas.models import Idea
    from src.workspaceChannels.models import WorkspaceChannel
    from src.users.models import User
    
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get related data
    idea = session.exec(select(Idea).where(Idea.id == project.idea_id)).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found for this project")
    
    validate_user_channel_access(user_id, idea.channel_id, session)
    
    # Populate relationships for response
    project.idea = idea
    channel = session.get(WorkspaceChannel, project.channel_id)
    project.channel = channel
    creator = session.get(User, project.created_by)
    project.creator = creator
    status = session.get(ProjectStatus, project.status_id)
    project.status = status
    
    return project

def filter_projects(
    session: Session,
    user_id: int,
    phase: Optional[str] = None,
    owner_id: Optional[int] = None,
    category_id: Optional[int] = None,
    publish_date: Optional[date] = None
) -> List[Project]:
    """
    Get a list of projects filtered by various criteria.

    Args:
        session: Database session
        user_id: The ID of the user requesting the projects
        phase: Optional phase filter (step name to match)
        owner_id: Optional owner ID to filter projects by
        category_id: Optional category ID to filter projects by
        publish_date: Optional publish date to filter projects by
    
    Returns:
        List[Project]: List of filtered project details
    
    Raises:
        HTTPException: If user doesn't have access to the channel of the projects
    """ 
    query = select(Project)
    if owner_id:
        query = query.where(Project.idea.has(user_id=owner_id))

    if publish_date:
        query = query.where(Project.publish_date == publish_date)
    
    if category_id:
        idea_ids = [row.idea_id for row in session.exec(select(IdeaCategory.idea_id).where(IdeaCategory.category_id == category_id)).all()]
        if idea_ids:
            query = query.where(Project.idea_id.in_(idea_ids))
        else:
            return []
    projects = session.exec(query).all()
    if not projects:
        return []
    
    # Note: Phase filtering commented out - steps not in MVP schema
    # if phase:
    #     filtered_projects = []
    #     for project in projects:
    #         project_steps = session.exec(
    #             select(ProjectDetailStep)
    #             .join(Step, ProjectDetailStep.step_id == Step.id)
    #             .where(
    #                 ProjectDetailStep.project_detail_id == project.id,
    #                 Step.name == phase,
    #                 ProjectDetailStep.status == StepStatus.IN_PROGRESS
    #             )
    #         ).all()
    #         
    #         if project_steps:
    #             filtered_projects.append(project)
    #     projects = filtered_projects
    result = []
    for project in projects:
        from src.workspaceChannels.models import WorkspaceChannel
        from src.users.models import User
        
        idea = session.exec(select(Idea).where(Idea.id == project.idea_id)).first()
        if idea and check_user_channel_access(user_id, idea.channel_id, session):
            # Populate relationships for response
            project.idea = idea
            channel = session.get(WorkspaceChannel, project.channel_id)
            project.channel = channel
            creator = session.get(User, project.created_by)
            project.creator = creator
            status = session.get(ProjectStatus, project.status_id)
            project.status = status
            result.append(project)
    return result

def mark_project_complete(project: Project, session: Session):
    """Mark a project as completed by updating its status"""
    # Get the completed status from the database
    completed_status = session.exec(
        select(ProjectStatus).where(ProjectStatus.name == ProjectStatusEnum.COMPLETED)
    ).first()
    
    if not completed_status:
        # Create the status if it doesn't exist
        completed_status = ProjectStatus(name=ProjectStatusEnum.COMPLETED)
        session.add(completed_status)
        session.commit()
        session.refresh(completed_status)
    
    project.status_id = completed_status.id
    session.add(project)
    session.commit()
    return project

def create_project_details_with_validation(
    project_details_data: dict,
    user_id: int,
    channel_id: int,
    session: Session
) -> Project:
    """
    Create a new project details entry with validation.
    
    Args:
        project_details_data: Dictionary containing the new project details
        user_id: The ID of the user creating the project details
        channel_id: The ID of the channel where the project belongs
        session: Database session
        
    Returns:
        Project: The created project details
    
    Raises:
        HTTPException: If user doesn't have access to the channel or if data is invalid
    """
    validate_user_channel_access(user_id, channel_id, session)
    
    # Create and validate project details
    project_details = Project(**project_details_data)
    session.add(project_details)
    session.commit()
    session.refresh(project_details)
    
    return project_details

def project_to_details_response(project: Project) -> dict:
    """
    Convert a Project model to ProjectWithDetails response format
    
    Args:
        project: Project model with populated relationships
        
    Returns:
        dict: Response data with all required fields
    """
    return {
        "id": project.id,
        "idea_id": project.idea_id,
        "channel_id": project.channel_id,
        "created_by": project.created_by,
        "status_id": project.status_id,
        "created_at": project.created_at,
        "publish_date": project.publish_date,
        "idea_title": project.idea.title if project.idea else "",
        "channel_name": project.channel.channel_name if project.channel else "",
        "creator_name": project.creator.name if project.creator else "",
        "status_name": project.status.name.value if project.status else ""
    }
