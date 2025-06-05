import pytest
from datetime import date
from unittest.mock import patch
from sqlmodel import Session
from fastapi.testclient import TestClient


class TestProjectsAPI:
    """Test suite for Projects API endpoints"""
    
    def test_create_project_success(self, client, session, test_idea, test_project_status, auth_headers):
        """Test successful project creation"""
        project_data = {
            "idea_id": test_idea.id,
            "channel_id": test_idea.channel_id,
            "status_id": test_project_status.id,
            "publish_date": "2024-12-25"
        }
        
        response = client.post("/projects/", json=project_data, headers=auth_headers)
        
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.text}")
        
        assert response.status_code == 201
        data = response.json()
        assert data["idea_id"] == test_idea.id
        assert data["channel_id"] == test_idea.channel_id
        assert data["status_id"] == test_project_status.id
        assert data["publish_date"] == "2024-12-25"
        assert "id" in data
        assert "created_by" in data

    def test_create_project_invalid_idea(self, client, auth_headers):
        """Test project creation with non-existent idea"""
        project_data = {
            "idea_id": 99999,
            "channel_id": 1,
            "status_id": 1,
            "publish_date": "2024-12-25"
        }
        
        response = client.post("/projects/", json=project_data, headers=auth_headers)
        assert response.status_code == 404

    def test_create_project_unauthorized(self, client):
        """Test project creation without authentication"""
        project_data = {
            "idea_id": 1,
            "channel_id": 1,
            "status_id": 1,
            "publish_date": "2024-12-25"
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

    def test_get_project_not_found(self, client, auth_headers):
        """Test project retrieval with non-existent ID"""
        response = client.get("/projects/99999", headers=auth_headers)
        
        assert response.status_code == 404
        assert "Project not found" in response.json()["detail"]

    def test_update_project_success(self, client, test_project, auth_headers):
        """Test successful project update"""
        update_data = {
            "publish_date": "2024-12-30"
        }
        
        response = client.put(f"/projects/{test_project.id}", json=update_data, headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["publish_date"] == "2024-12-30"
        assert data["id"] == test_project.id

    def test_complete_project_success(self, client, session, test_project, auth_headers):
        """Test successful project completion"""
        response = client.post(f"/projects/{test_project.id}/complete", headers=auth_headers)
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.text}")
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
