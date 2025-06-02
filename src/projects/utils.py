from sqlmodel import Session, select
from fastapi import HTTPException, status
from typing import Optional, List
from src.projects.models import ProjectDetail
from src.tags.models import ProjectTag
from src.channels.models import ChannelUser
from src.ideas.models import Idea
from datetime import date
# from src.ideas.models import IdeaCategoryLink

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

def get_project_with_validation(project_id: int, user_id: int, session: Session) -> ProjectDetail:
    """
    Get a project by ID with validation that the user has access to it.

    Args:
        project_id: The ID of the project
        user_id: The ID of the user requesting the project
        session: Database session
    
    Returns:
        ProjectDetail: The project details object
    
    Raises:
        HTTPException: If project not found or user doesn't have access
    """
    project = session.get(ProjectDetail, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    idea = session.exec(select(Idea).where(Idea.id == project.idea_id)).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found for this project")
    
    validate_user_channel_access(user_id, idea.channel_id, session)
    project.idea = idea
    return project

def filter_projects(
    session: Session,
    user_id: int,
    phase: Optional[str] = None,
    tag: Optional[int] = None,
    owner_id: Optional[int] = None,
    category_id: Optional[int] = None,
    publish_date: Optional[date] = None
) -> List[ProjectDetail]:
    """
    Get a list of projects filtered by various criteria.

    Args:
        session: Database session
        user_id: The ID of the user requesting the projects
        phase: Optional phase filter (0, 1, or 2)
        tag: Optional tag ID to filter projects by
        owner_id: Optional owner ID to filter projects by
        category_id: Optional category ID to filter projects by
        publish_date: Optional publish date to filter projects by
    
    Returns:
        List[ProjectDetail]: List of filtered project details
    
    Raises:
        HTTPException: If user doesn't have access to the channel of the projects
    """


    query = select(ProjectDetail)
    
    if owner_id:
        query = query.where(ProjectDetail.idea.user_id == owner_id)

    if publish_date:
        query = query.where(ProjectDetail.publish_date == publish_date)
    
    if tag:
        query = query.join(ProjectTag, ProjectTag.project_id == ProjectDetail.id).where(ProjectTag.tag_id == tag)
    
    # if category_id:
    #     idea_ids = [row.idea_id for row in session.exec(select(IdeaCategoryLink.idea_id).where(IdeaCategoryLink.category_id == category_id)).all()]
    #     if idea_ids:
    #         query = query.where(ProjectDetail.idea_id.in_(idea_ids))
    #     else:
    #         return []
    
    # if phase is not None:
    #     filtered_projects = []
    #     for project in session.exec(query).all():
    #         steps = session.exec(select(Step).where(Step.project_id == project.id)).all()
    #         if not steps:
    #             continue
    #         if phase == 0:
    #             if all(step.status == 0 for step in steps):
    #                 filtered_projects.append(project)
    #         elif phase == 1:
    #             if any(step.status == 1 for step in steps):
    #                 filtered_projects.append(project)
    #         elif phase == 2:
    #             if all(step.status == 2 for step in steps):
    #                 filtered_projects.append(project)
    #     projects = filtered_projects
    # else:
    #     projects = session.exec(query).all()

    projects = session.exec(query).all()
    
    result = []
    for project in projects:
        idea = session.exec(select(Idea).where(Idea.id == project.idea_id)).first()
        if idea and check_user_channel_access(user_id, idea.channel_id, session):
            project.idea = idea
            result.append(project)
    return result

def mark_project_complete(project: ProjectDetail, session: Session):
    # Aquí deberías actualizar el estado del proyecto (ejemplo: status = 'complete')
    # project.status = 'complete'
    session.add(project)
    session.commit()
    return project

def create_project_details_with_validation(
    project_details_data: dict,
    user_id: int,
    channel_id: int,
    session: Session
) -> ProjectDetail:
    """
    Create a new project details entry with validation.
    
    Args:
        project_details_data: Dictionary containing the new project details
        user_id: The ID of the user creating the project details
        channel_id: The ID of the channel where the project belongs
        session: Database session
        
    Returns:
        ProjectDetail: The created project details
    
    Raises:
        HTTPException: If user doesn't have access to the channel or if data is invalid
    """
    validate_user_channel_access(user_id, channel_id, session)
    
    # Create and validate project details
    project_details = ProjectDetail(**project_details_data)
    session.add(project_details)
    session.commit()
    session.refresh(project_details)
    
    return project_details
