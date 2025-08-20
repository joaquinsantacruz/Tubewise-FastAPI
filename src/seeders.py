"""
Database seeder for default values
This script populates tables that require default enum values
"""
from sqlmodel import Session, select

from src.db import engine
from src.logging_config import get_logger

# Get logger for this module
logger = get_logger(__name__)

# Import all models to ensure they are registered with SQLModel
import src.models
from src.ideas.enums import IdeaStateEnum
from src.ideas.models import IdeaState
from src.priorities.models import Priority
from src.priorities.enums import PriorityEnum
from src.project_tasks.enums import TaskStatusEnum
from src.project_tasks.models import TaskStatus
from src.projects.models import ProjectStatus
from src.projects.enums import ProjectStatusEnum
from src.roles.enums import RoleEnum
from src.roles.models import Role


def seed_project_statuses(session: Session):
    """Seed project statuses table with default values"""
    logger.info("Seeding project statuses...")
    
    # Check what statuses already exist
    existing_statuses = session.exec(select(ProjectStatus)).all()
    existing_names = [status.name for status in existing_statuses]
    
    # Define all required statuses
    required_statuses = [
        (1, ProjectStatusEnum.pending),
        (2, ProjectStatusEnum.in_progress), 
        (3, ProjectStatusEnum.completed)
    ]
    
    # Add missing statuses
    added_count = 0
    for status_id, status_name in required_statuses:
        if status_name not in existing_names:
            status = ProjectStatus(id=status_id, name=status_name)
            session.add(status)
            added_count += 1
            logger.info(f"  Adding: ID {status_id}, Name: {status_name}")
    
    if added_count > 0:
        session.commit()
        logger.info(f"Created {added_count} project statuses")
    else:
        logger.info("All project statuses already exist")


def seed_priorities(session: Session):
    """Seed priorities table with default values"""
    logger.info("Seeding priorities...")
    
    # Check what priorities already exist
    existing_priorities = session.exec(select(Priority)).all()
    existing_names = [priority.name for priority in existing_priorities]
      # Define all required priorities
    required_priorities = [
        (1, PriorityEnum.low),      # "low"
        (2, PriorityEnum.medium),   # "medium"
        (3, PriorityEnum.high)      # "high"
    ]
    
    # Add missing priorities
    added_count = 0
    for priority_id, priority_name in required_priorities:
        if priority_name not in existing_names:
            priority = Priority(id=priority_id, name=priority_name)
            session.add(priority)
            added_count += 1
            logger.info(f"  Adding: ID {priority_id}, Name: {priority_name}")
    
    if added_count > 0:
        session.commit()
        logger.info(f"Created {added_count} priorities")
    else:
        logger.info("All priorities already exist")


def seed_roles(session: Session):
    """Seed roles table with default values"""
    logger.info("Seeding roles...")
    
    # Check what roles already exist
    existing_roles = session.exec(select(Role)).all()
    existing_names = [role.name for role in existing_roles]
    
    # Define all required roles
    required_roles = [
        (1, RoleEnum.channel_manager),
        (2, RoleEnum.collaborator)
    ]
    
    # Add missing roles
    added_count = 0
    for role_id, role_name in required_roles:
        if role_name not in existing_names:
            role = Role(id=role_id, name=role_name)
            session.add(role)
            added_count += 1
            logger.info(f"  Adding: ID {role_id}, Name: {role_name}")
    
    if added_count > 0:
        session.commit()
        logger.info(f"Created {added_count} roles")
    else:
        logger.info("All roles already exist")


def seed_idea_states(session: Session):
    """Seed idea states table with default values"""
    logger.info("Seeding idea states...")
    
    # Check what states already exist
    existing_states = session.exec(select(IdeaState)).all()
    existing_names = [state.name for state in existing_states]
    
    # Define all required states
    required_states = [
        (1, IdeaStateEnum.scrapped),
        (2, IdeaStateEnum.idea),
        (3, IdeaStateEnum.project)
    ]
    
    # Add missing states
    added_count = 0
    for state_id, state_name in required_states:
        if state_name not in existing_names:
            state = IdeaState(id=state_id, name=state_name)
            session.add(state)
            added_count += 1
            logger.info(f"  Adding: ID {state_id}, Name: {state_name}")
    
    if added_count > 0:
        session.commit()
        logger.info(f"Created {added_count} idea states")
    else:
        logger.info("All idea states already exist")


def seed_task_statuses(session: Session):
    """Seed task statuses table with default values"""
    logger.info("Seeding task statuses...")
    
    # Check what statuses already exist
    existing_statuses = session.exec(select(TaskStatus)).all()
    existing_names = [status.name for status in existing_statuses]
      # Define all required statuses
    required_statuses = [
        (1, TaskStatusEnum.not_started),
        (2, TaskStatusEnum.in_progress),
        (3, TaskStatusEnum.submitted),
        (4, TaskStatusEnum.modification_requested),
        (5, TaskStatusEnum.completed)
    ]
    
    # Add missing statuses
    added_count = 0
    for status_id, status_name in required_statuses:
        if status_name not in existing_names:
            status = TaskStatus(id=status_id, name=status_name)
            session.add(status)
            added_count += 1
            logger.info(f"  Adding: ID {status_id}, Name: {status_name}")
    
    if added_count > 0:
        session.commit()
        logger.info(f"Created {added_count} task statuses")
    else:
        logger.info("All task statuses already exist")


def run_seeders():
    """Run all seeders"""
    logger.info("Starting database seeding...")
    
    with Session(engine) as session:
        try:
            # Run all seeders
            seed_project_statuses(session)
            seed_priorities(session)
            seed_roles(session)
            seed_idea_states(session)
            seed_task_statuses(session)
            
            logger.info("Database seeding completed successfully!")
            
        except Exception as e:
            logger.error(f"Error during seeding: {e}")
            session.rollback()
            raise


def main():
    """Main function to run seeders"""
    run_seeders()


if __name__ == "__main__":
    main()
