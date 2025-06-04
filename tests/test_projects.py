import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine, select
from sqlmodel.pool import StaticPool
from datetime import date, datetime, timezone
from io import BytesIO
from unittest.mock import patch, MagicMock

# Ensure the src directory is in the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Application imports
from src.main import app
from src.db import get_session
from src.projects.models import ProjectDetail, ProjectDetailCreate, ProjectDetailUpdate, ProjectFile, ProjectStatus
from src.ideas.models import Idea, IdeaCreate, IdeaPriority
from src.users.models import User, UserCreate
from src.channels.models import Channel, ChannelUser
from src.tags.models import Tag, ProjectTag
from src.categories.models import Category, IdeaCategories
from src.steps.models import Step, ProjectDetailStep, StepStatus
from src.auth.utils import hash_password, create_access_token


@pytest.fixture(name="session")
def session_fixture():
    """Create an in-memory database for testing"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session):
    """Create test client with database session override"""
    def get_session_override():
        yield session

    app.dependency_overrides[get_session] = get_session_override
    
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="test_user")
def test_user_fixture(session):
    """Create a test user"""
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
    channel = Channel(
        name="Test Channel",
        description="Test channel description"
    )
    session.add(channel)
    session.commit()
    session.refresh(channel)
    
    # Add user to channel
    channel_user = ChannelUser(
        user_id=test_user.id,
        channel_id=channel.id
    )
    session.add(channel_user)
    session.commit()
    
    return channel


@pytest.fixture(name="test_idea")
def test_idea_fixture(session, test_user, test_channel):
    """Create a test idea"""
    idea = Idea(
        title="Test Idea",
        description="Test idea description",
        priority=IdeaPriority.MEDIUM,
        user_id=test_user.id,
        channel_id=test_channel.id
    )
    session.add(idea)
    session.commit()
    session.refresh(idea)
    return idea


@pytest.fixture(name="test_project")
def test_project_fixture(session, test_idea):
    """Create a test project"""
    project = ProjectDetail(
        idea_id=test_idea.id,
        publish_date=date.today(),
        reschedulable=True,
        steps_amount=3,
        status=ProjectStatus.PENDING
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


@pytest.fixture(name="auth_headers")
def auth_headers_fixture(test_user):
    """Create authentication headers"""
    token = create_access_token(data={"sub": test_user.email})
    return {"Authorization": f"Bearer {token}"}


class TestProjectsAPI:
    """Test suite for Projects API endpoints"""
    
    def test_create_project_success(self, client, session, test_idea, auth_headers):
        """Test successful project creation"""
        project_data = {
            "idea_id": test_idea.id,
            "publish_date": "2024-12-25",
            "reschedulable": True,
            "steps_amount": 5
        }
        
        response = client.post("/projects/", json=project_data, headers=auth_headers)
        
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.text}")
        
        assert response.status_code == 201
        data = response.json()
        assert data["idea_id"] == test_idea.id
        assert data["publish_date"] == "2024-12-25"
        assert data["reschedulable"] is True
        assert data["steps_amount"] == 5
        assert data["status"] == ProjectStatus.PENDING
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_project_invalid_idea(self, client, auth_headers):
        """Test project creation with non-existent idea"""
        project_data = {
            "idea_id": 99999,
            "publish_date": "2024-12-25",
            "reschedulable": True,
            "steps_amount": 5
        }
        
        response = client.post("/projects/", json=project_data, headers=auth_headers)
        
        assert response.status_code == 404
        assert "Idea not found" in response.json()["detail"]

    def test_create_project_unauthorized(self, client):
        """Test project creation without authentication"""
        project_data = {
            "idea_id": 1,
            "publish_date": "2024-12-25",
            "reschedulable": True,
            "steps_amount": 5
        }
        
        response = client.post("/projects/", json=project_data)
        
        assert response.status_code == 401

    def test_list_projects_empty(self, client, auth_headers):
        """Test listing projects when none exist"""
        response = client.get("/projects/", headers=auth_headers)
        
        assert response.status_code == 200
        assert response.json() == []

    def test_list_projects_success(self, client, test_project, auth_headers):
        """Test successful project listing"""
        response = client.get("/projects/", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == test_project.id
        assert data[0]["idea_id"] == test_project.idea_id

    def test_get_project_success(self, client, test_project, auth_headers):
        """Test successful project retrieval"""
        response = client.get(f"/projects/{test_project.id}", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_project.id
        assert data["idea_id"] == test_project.idea_id
        assert data["status"] == test_project.status

    def test_get_project_not_found(self, client, auth_headers):
        """Test project retrieval with non-existent ID"""
        response = client.get("/projects/99999", headers=auth_headers)
        
        assert response.status_code == 404
        assert "Project not found" in response.json()["detail"]

    def test_update_project_success(self, client, test_project, auth_headers):
        """Test successful project update"""
        update_data = {
            "publish_date": "2024-12-30",
            "reschedulable": False,
            "steps_amount": 7,
            "status": ProjectStatus.IN_PROGRESS
        }
        
        response = client.put(f"/projects/{test_project.id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["publish_date"] == "2024-12-30"
        assert data["reschedulable"] is False
        assert data["steps_amount"] == 7
        assert data["status"] == ProjectStatus.IN_PROGRESS
        assert data["id"] == test_project.id    
        
    def test_complete_project_success(self, client, session, test_project, auth_headers):
        """Test successful project completion"""
        response = client.post(f"/projects/{test_project.id}/complete", headers=auth_headers)
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.text}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ProjectStatus.COMPLETED
        
        # Verify in database
        session.refresh(test_project)
        assert test_project.status == ProjectStatus.COMPLETED

    def test_upload_file_success(self, client, test_project, auth_headers):
        """Test successful file upload"""
        with patch('src.projects.router.upload_to_s3') as mock_upload:
            mock_upload.return_value = "test/path/file.jpg"
            
            # Create a mock file
            file_content = b"fake image content"
            files = {
                "file": ("test.jpg", BytesIO(file_content), "image/jpeg")
            }
            
            response = client.post(
                f"/projects/{test_project.id}/upload",
                files=files,
                headers=auth_headers
            )
            
            print(f"Response status: {response.status_code}")
            print(f"Response body: {response.text}")
            
            assert response.status_code == 201
            data = response.json()
            assert data["message"] == "File uploaded"
            assert "file_id" in data
            
            # Verify upload was called
            mock_upload.assert_called_once()
