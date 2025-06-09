# Pytest configuration file
import os
import sys
import pytest
from datetime import date
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

# Ensure the src directory is in the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Application imports
from src.main import app
from src.db import get_session
from src.models import *

# Import shared fixtures
pytest_plugins = []


# In-memory database for tests
@pytest.fixture(name="session")
def session_fixture():
    # Create an in-memory database for testing
    engine = create_engine(
        "sqlite://",  # SQLite in-memory
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session):
    # Dependency override for the DB session in tests
    def get_session_override():
        yield session

    # Override the session dependency
    app.dependency_overrides[get_session] = get_session_override
    
    # Create test client
    client = TestClient(app)
    
    # Yield client and clean up after
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="test_user")
def test_user_fixture(session):
    """Create a test user"""
    from src.users.models import User, UserCreate
    from src.auth.utils import hash_password
    
    user_data = UserCreate(
        name="Test User",
        email="test@example.com",
        password="testpassword"
    )
    user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password)
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture(name="test_channel")
def test_channel_fixture(session, test_user):
    """Create a test channel"""
    from src.workspaceChannels.models import WorkspaceChannel, ChannelUser
    from src.workspaces.models import Workspace
    from src.roles.models import Role, RoleEnum
    
    # First create a workspace since channels need workspace_id
    workspace = Workspace(
        name="Test Workspace",
        owner_id=test_user.id
    )
    session.add(workspace)
    session.commit()
    session.refresh(workspace)
    
    channel = WorkspaceChannel(
        channel_name="Test Channel",
        workspace_id=workspace.id
    )
    session.add(channel)
    session.commit()
    session.refresh(channel)
    
    # Create a role for the channel user
    role = Role(name=RoleEnum.CHANNEL_MANAGER)
    session.add(role)
    session.commit()
    session.refresh(role)
    
    # Add user to channel
    channel_user = ChannelUser(
        user_id=test_user.id,
        channel_id=channel.id,
        role_id=role.id
    )
    session.add(channel_user)
    session.commit()
    
    return channel


@pytest.fixture(name="test_idea_state")
def test_idea_state_fixture(session):
    from src.ideas.models import IdeaState
    state = IdeaState(name="idea")
    session.add(state)
    session.commit()
    session.refresh(state)
    return state


@pytest.fixture(name="test_idea")
def test_idea_fixture(session, test_user, test_channel, test_idea_state):
    """Create a test idea"""
    from src.ideas.models import Idea
    from src.priorities.models import Priority, PriorityEnum
    
    # First create a priority
    priority = Priority(name=PriorityEnum.MEDIUM)
    session.add(priority)
    session.commit()
    session.refresh(priority)

    idea = Idea(
        title="Test Idea",
        summary="Test idea description",
        priority_id=priority.id,
        state_id=test_idea_state.id,
        created_by=test_user.id,
        channel_id=test_channel.id
    )
    session.add(idea)
    session.commit()
    session.refresh(idea)
    return idea


@pytest.fixture(name="test_project")
def test_project_fixture(session, test_idea, test_project_status):
    """Create a test project"""
    from src.projects.models import Project
    
    project = Project(
        idea_id=test_idea.id,
        channel_id=test_idea.channel_id,
        status_id=test_project_status.id,
        publish_date=date.today(),
        created_by=test_idea.created_by
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


@pytest.fixture(name="test_project_status")
def test_project_status_fixture(session):
    """Create a test project status"""
    from src.projects.models import ProjectStatus, ProjectStatusEnum
    
    status = ProjectStatus(name=ProjectStatusEnum.pending)
    session.add(status)
    session.commit()
    session.refresh(status)
    return status


@pytest.fixture(name="auth_headers")
def auth_headers_fixture(test_user):
    """Create authentication headers"""
    from src.auth.utils import create_access_token
    
    token = create_access_token(data={"sub": test_user.email})
    return {"Authorization": f"Bearer {token}"}


# Custom pytest configuration for this project
def pytest_configure(config):
    # You can add custom markers here
    config.addinivalue_line(
        "markers", "integration: mark a test as an integration test"
    )
    config.addinivalue_line(
        "markers", "unit: mark a test as a unit test"
    )
