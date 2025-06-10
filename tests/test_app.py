"""
Basic application tests to verify the FastAPI app works correctly
"""
import pytest
from fastapi.testclient import TestClient


def test_app_startup():
    """Test that the application starts without errors"""
    from src.main import app
    assert app is not None
    assert app.title == "Tubewise API"


def test_root_endpoint(client: TestClient):
    """Test the root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert data["message"] == "FastAPI working from EC2!"


def test_docs_endpoint(client: TestClient):
    """Test that the OpenAPI docs endpoint is accessible"""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_openapi_endpoint(client: TestClient):
    """Test that the OpenAPI JSON endpoint works"""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert "openapi" in data
    assert "info" in data
    assert data["info"]["title"] == "Tubewise API"
