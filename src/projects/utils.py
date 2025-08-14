from sqlmodel import Session, select
from fastapi import HTTPException, status
from typing import Optional, List
from datetime import date
from src.project_tasks.models import FreestyleTaskCreate, ProjectTask, ProjectTaskPublic, TaskStatus, TaskStatusEnum
from src.project_templates.models import ProjectTemplate
from src.project_tasks.utils import assign_tasks_to_project_from_template
from src.categories.models import IdeaCategory
from src.ideas.models import Idea
from src.projects.models import Project, ProjectDetailsWithActions, ProjectPublic, ProjectStatus, ProjectStatusEnum, ProjectWithDetails
from src.roles.models import Role, RoleEnum
from src.users.models import User
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
 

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
    Get a project by ID with validation that the user is a channel manager.

    Args:
        project_id: The ID of the project
        user_id: The ID of the user requesting the project
        session: Database session
    
    Returns:
        Project: The project details object with related data populated
    
    Raises:
        HTTPException: If project not found or user is not a channel manager
    """
    
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get related data
    idea = session.exec(select(Idea).where(Idea.id == project.idea_id)).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found for this project")
    
    validate_user_is_channel_manager(user_id, idea.channel_id, session)
    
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
    owner_id: Optional[int] = None,
    channel_id: Optional[int] = None,
    category_id: Optional[int] = None,
    publish_date: Optional[date] = None,
    priority_id: Optional[int] = None,
    status_id: Optional[int] = None
) -> List[Project]:
    """
    Get a list of projects filtered by various criteria.

    Args:
        session: Database session
        user_id: The ID of the user requesting the projects
        owner_id: Optional owner ID to filter projects by
        category_id: Optional category ID to filter projects by
        publish_date: Optional publish date to filter projects by
        priority_id: Optional priority ID to filter projects by idea priority
        status_id: Optional status ID to filter projects by status
    
    Returns:
        List[Project]: List of filtered project details
    
    Raises:
        HTTPException: If user doesn't have access to the channel of the projects
    """
    
    query = select(Project)
    if owner_id:
        query = query.where(Project.idea.has(user_id=owner_id))

    if channel_id:
        query = query.where(Project.channel_id == channel_id)

    if publish_date:
        query = query.where(Project.publish_date == publish_date)
    
    if status_id:
        query = query.where(Project.status_id == status_id)
    
    if priority_id:
        query = query.where(Project.idea.has(priority_id=priority_id))
    
    if category_id:
        idea_ids = [row.idea_id for row in session.exec(select(IdeaCategory.idea_id).where(IdeaCategory.category_id == category_id)).all()]
        if idea_ids:
            query = query.where(Project.idea_id.in_(idea_ids))
        else:
            return []
        
    projects = session.exec(query).all()
    if not projects:
        return []
     
    result = []
    for project in projects:
        idea = session.exec(select(Idea).where(Idea.id == project.idea_id)).first()
        if idea and check_user_is_channel_manager(user_id, idea.channel_id, session):
            project.idea = idea

            channel = session.get(WorkspaceChannel, project.channel_id)
            project.channel = channel

            creator = session.get(User, project.created_by)
            project.creator = creator

            status = session.get(ProjectStatus, project.status_id)
            project.status = status
            
            if project.template_id:
                template = session.get(ProjectTemplate, project.template_id)
                project.template = template

            result.append(project)
            
            
    return result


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

def project_to_details_response(project: Project) -> ProjectWithDetails:
    """
    Convert a Project model to ProjectWithDetails response format
    
    Args:
        project: Project model with populated relationships
        session: Database session for getting project actions
        
    Returns:
        dict: Response data with all required fields including actions
    """
    return ProjectWithDetails(
        id=project.id,
        idea_id=project.idea_id,
        channel_id=project.channel_id,
        created_by=project.created_by,
        status_id=project.status_id,
        template_id=project.template_id,
        created_at=project.created_at,
        publish_date=project.publish_date,
        idea_title=project.idea.title if project.idea else "",
        channel_name=project.channel.channel_name if project.channel else "",
        creator_name=project.creator.name if project.creator else "",
        status_name=project.status.name.value if project.status else ""
    )

def project_to_details_response_with_actions(project: Project, session: Session) -> ProjectDetailsWithActions:
    """
    Convert a Project model to ProjectWithDetails response format
    
    Args:
        project: Project model with populated relationships
        session: Database session for getting project actions
        
    Returns:
        dict: Response data with all required fields including actions
    """

    completed_status_id = session.exec(
        select(TaskStatus).where(TaskStatus.name == TaskStatusEnum.completed)
    ).first().id

    total_tasks = len(project.tasks) if project.tasks else 0
    completed_tasks = len([task for task in project.tasks if task.status_id == completed_status_id]) if project.tasks else 0
    uncompleted_tasks = total_tasks - completed_tasks
   
    return ProjectDetailsWithActions(
        id=project.id,
        idea_id=project.idea_id,
        channel_id=project.channel_id,
        created_by=project.created_by,
        status_id=project.status_id,
        template_id=project.template_id,
        created_at=project.created_at,
        publish_date=project.publish_date,
        idea_title=project.idea.title if project.idea else "",
        channel_name=project.channel.channel_name if project.channel else "",
        creator_name=project.creator.name if project.creator else "",
        status_name=project.status.name.value if project.status else "",
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        uncompleted_tasks=uncompleted_tasks,
        actions=get_project_actions(project.id, session)
    )


def create_project(
    idea_id: int,
    channel_id: int,
    created_by: int,
    session: Session,
    template_id: int,
) -> Project:
    """
    Create a new project with default values.
    
    Args:
        idea_id: The ID of the idea this project is based on
        channel_id: The ID of the channel where the project belongs
        created_by: The ID of the user creating the project
        
    Returns:
        Project: The created project object
    """
    project = Project(
        idea_id=idea_id,
        channel_id=channel_id,
        created_by=created_by,
        template_id=template_id,
    )

    session.add(project)
    session.flush()
    session.refresh(project)    

    priority_id = session.exec(
        select(Idea.priority_id).where(Idea.id == idea_id)
    ).first()

    if not priority_id:
        raise HTTPException(status_code=404, detail="Idea not found or has no priority set")

    if template_id:
        assign_tasks_to_project_from_template(project_id=project.id, template_id=template_id, priority_id=priority_id, session=session)

    return project


def get_tasks_by_project_id(
    project_id: int,
    session: Session,
    current_user_id: int
) -> dict:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    validate_user_is_channel_manager(current_user_id, project.channel_id, session)

    tasks = session.exec(
        select(ProjectTask).where(ProjectTask.project_id == project_id)
    ).all()

    task_list = []
    for task_data in tasks:
        task_dict = {
            "id": task_data.id,
            "project_id": task_data.project_id,
            "template_task_id": task_data.template_task_id,
            "is_from_template": task_data.is_from_template,
            "name": task_data.name,
            "instruction": task_data.instruction,
            "assignee_id": task_data.assignee_id,
            "deadline": task_data.deadline,
            "priority_id": task_data.priority_id,
            "status_id": task_data.status_id,
            "created_by": task_data.created_by,
            "created_at": task_data.created_at,
            "user": {
            "id": task_data.assignee.id if task_data.assignee else None,
            "name": task_data.assignee.name if task_data.assignee else None,
            "email": task_data.assignee.email if task_data.assignee else None,
            "profile_picture": task_data.assignee.profile_picture if task_data.assignee else None
            } if task_data.assignee else None

        }
        task_list.append(task_dict)

    return {
        "tasks": task_list
    }


def get_tasks_by_project_id_for_collaborators(
    project_id: int,
    session: Session,
    current_user_id: int
) -> List[dict]:
    """
    Get tasks for a project with user details for collaborators.
    
    Args:
        project_id: The ID of the project to get tasks for
        session: Database session
        current_user_id: The ID of the current user
        
    Returns:
        List[dict]: List of tasks with user details
    """
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    tasks = session.exec(
        select(ProjectTask).where(
            ProjectTask.project_id == project_id,
            ProjectTask.assignee_id == current_user_id
        )
    ).all()

    task_list = []
    for task_data in tasks:
        task_dict = {
            "id": task_data.id,
            "project_id": task_data.project_id,
            "template_task_id": task_data.template_task_id,
            "is_from_template": task_data.is_from_template,
            "name": task_data.name,
            "instruction": task_data.instruction,
            "assignee_id": task_data.assignee_id,
            "deadline": task_data.deadline,
            "priority_id": task_data.priority_id,
            "status_id": task_data.status_id,
            "created_by": task_data.created_by,
            "created_at": task_data.created_at,
            "user": {
                "id": task_data.assignee.id if task_data.assignee else None,
                "name": task_data.assignee.name if task_data.assignee else None,
                "email": task_data.assignee.email if task_data.assignee else None,
                "profile_picture": task_data.assignee.profile_picture if task_data.assignee else None
            } if task_data.assignee else None
        }
        task_list.append(task_dict)

    return task_list


def get_project_actions(project_id: int, session: Session) -> str:
    """
    Determine project actions based on the status of its tasks.
    
    Args:
        project_id: The ID of the project to analyze
        session: Database session
        
    Returns:
        str: Action string based on task status:
            - "Assign tasks": No tasks have assigned users
            - "Project contains unassigned tasks": Some tasks unassigned, some assigned
            - "Delivery pending review": Any task is in submitted status (status_id = 3)
            - "No actions": All tasks are in progress (status_id = 2)
    """
    # Get all tasks for the project
    tasks = session.exec(
        select(ProjectTask).where(ProjectTask.project_id == project_id)
    ).all()
    
    # If no tasks exist, return "Assign tasks"
    if not tasks:
        return "Assign tasks"
    
    # Check for submitted tasks first (highest priority)
    submitted_tasks = [task for task in tasks if task.status_id == 3]
    if submitted_tasks:
        return "Delivery pending review"
    
    # Check assignment status
    unassigned_tasks = [task for task in tasks if task.assignee_id is None]
    assigned_tasks = [task for task in tasks if task.assignee_id is not None]
    
    # If no tasks are assigned
    if len(unassigned_tasks) == len(tasks):
        return "Assign tasks"
    
    # If some tasks are unassigned but others are assigned
    if unassigned_tasks and assigned_tasks:
        return "Project contains unassigned tasks"
    
    # Check if all assigned tasks are in progress (status_id = 2)
    in_progress_tasks = [task for task in tasks if task.status_id == 2]
    if len(in_progress_tasks) == len(tasks):
        return "No actions"
    
    # Default fallback for any other scenario
    return "No actions"

def assign_deadline_to_tasks(
    project_id: int,
    publish_date: date,
    session: Session
) -> None:
    """
    Assign the publish date as the deadline for all tasks in a project.
    
    Args:
        project_id: The ID of the project whose tasks will be updated
        publish_date: The date to set as the deadline for all tasks
        session: Database session
    """
    tasks = session.exec(
        select(ProjectTask).where(ProjectTask.project_id == project_id)
    ).all()
    
    for task in tasks:
        task.deadline = publish_date
        session.add(task)
    
    session.commit()

def set_project_status_in_progress(
    project: Project,
    session: Session
) -> Project:
    """
    Set a project's status to 'in_progress'.
    
    Args:
        project: The project to update
        session: Database session
        
    Returns:
        Project: The updated project
        
    Raises:
        ValueError: If the 'in_progress' status is not found in the database
        RuntimeError: If the database operation fails
    """
    try:
        project_in_progress_status = session.exec(
            select(ProjectStatus).where(ProjectStatus.name == ProjectStatusEnum.in_progress)
        ).first()
        
        if not project_in_progress_status:
            raise ValueError("'in_progress' status not found in database")
        
        if project.status_id != project_in_progress_status.id:
            project.status_id = project_in_progress_status.id
            session.add(project)
            
        return project
        
    except ValueError:
        raise
    except Exception as e:
        raise RuntimeError(f"Failed to update project status: {str(e)}")


def set_project_status_completed(
    project: Project,
    session: Session
) -> Project:
    """
    Set a project's status to 'completed'.

    Args:
        project: The project to update
        session: Database session

    Returns:
        Project: The updated project

    Raises:
        ValueError: If the 'completed' status is not found in the database
        RuntimeError: If the database operation fails
    """
    try:
        project_completed_status = session.exec(
            select(ProjectStatus).where(ProjectStatus.name == ProjectStatusEnum.completed)
        ).first()

        if not project_completed_status:
            raise ValueError("'completed' status not found in database")

        if project.status_id != project_completed_status.id:
            project.status_id = project_completed_status.id
            session.add(project)

        return project

    except ValueError:
        raise
    except Exception as e:
        raise RuntimeError(f"Failed to update project status: {str(e)}")


def get_uncompleted_tasks(
    project: Project,
    session: Session
) -> int:
    """
    Get the count of uncompleted tasks for a project.

    Args:
        project: The project to check
        session: Database session
    
    Returns:
        int: The number of uncompleted tasks in the project
    """
    tasks = session.exec(
        select(ProjectTask).where(ProjectTask.project_id == project.id)
    ).all()

    completed_status = session.exec(
        select(TaskStatus).where(TaskStatus.name == TaskStatusEnum.completed)
    ).first()
    
    if not completed_status:
        raise ValueError("'completed' status not found in database")
    
    completed_status_id = completed_status.id
    uncompleted_tasks = [task for task in tasks if task.status_id != completed_status_id]
    return len(uncompleted_tasks)


def create_freestyle_project(
    task_details: FreestyleTaskCreate,
    user_id: int,
    session: Session
) -> ProjectPublic:
    """
    Create a freestyle project with its first freestyle task.

    Args:
        task_details: Details of the freestyle task to create
        user_id: The ID of the user creating the task
        session: Database session
        
    Returns:
        ProjectPublic: The created project containing the freestyle task
    """
    # Validate that the user has access to the channel
    validate_user_is_channel_manager(user_id, task_details.channel_id, session)
    
    # Create the idea directly without using the validation function to avoid separate commit
    idea = Idea(
        title=task_details.task_name,
        summary=task_details.instructions,
        priority_id=1,  # Default priority
        channel_id=task_details.channel_id,
        created_by=user_id
    )
    session.add(idea)
    session.flush()
    session.refresh(idea)

    # Create the project using the idea
    project = Project(
        idea_id=idea.id,
        channel_id=task_details.channel_id,
        created_by=user_id,
        publish_date=task_details.deadline
    )
    session.add(project)
    session.flush()
    session.refresh(project)

    # Create the freestyle task
    freestyle_task = ProjectTask(
        project_id=project.id,
        template_task_id=None,
        is_from_template=False,
        name=task_details.task_name,
        instruction=task_details.instructions,
        assignee_id=task_details.assignee_id,
        deadline=task_details.deadline,
        priority_id=1,  # Default priority
        status_id=1,    # Default status (not_started)
        created_by=user_id,
        order=1         # First task in the project
    )

    session.add(freestyle_task)
    session.commit()
    session.refresh(freestyle_task)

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