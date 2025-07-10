from fastapi import FastAPI, WebSocket, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlmodel import Session
from src.users.router import router as users_router
from src.auth.router import router as auth_router
from src.workspaceChannels.router import router as channels_router
from src.projects.router import router as projects_router
from src.project_tasks.router import router as project_tasks_router
from src.workspaceChannelInvites.router import router as workspace_channel_invites_router
from src.workspaces.router import router as workspaces_router
from src.ideas.router import router as ideas_router
from src.categories.router import router as categories_router
from src.project_templates.router import router as project_templates_router
from src.chat.router import router as chat_router
from src.chat.websocket import (
    websocket_group_endpoint,
    websocket_dm_endpoint,
    websocket_project_endpoint,
    websocket_task_endpoint
)
from src.db import get_session
import os
from dotenv import load_dotenv
from starlette.middleware.sessions import SessionMiddleware
from src.logging_config import setup_logging
from src.middleware.logging_middleware import LoggingMiddleware, ErrorLoggingMiddleware
import logging

# Import all models to ensure they are registered with SQLModel
import src.models

load_dotenv()

# Initialize logging (CloudWatch + console)
# Disable CloudWatch for local development unless explicitly enabled
enable_cloudwatch = os.getenv("ENABLE_CLOUDWATCH_LOGGING", "false").lower() == "true"
enable_logging = os.getenv("ENABLE_LOGGING", "true").lower() == "true"

setup_logging(enable_cloudwatch=enable_cloudwatch, enable_logging=enable_logging)

# Test logging setup
if enable_logging:
    test_logger = logging.getLogger("main")
    test_logger.info("FastAPI application starting up")

@asynccontextmanager
async def lifespan(app: FastAPI): 
    yield

app = FastAPI(
    lifespan=lifespan,
    title="Tubewise API",
    version="0.1.0",)

origins = os.getenv("CORS_ORIGINS", "").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY"))

# Add logging middleware (before routers)
app.add_middleware(LoggingMiddleware)
app.add_middleware(ErrorLoggingMiddleware)

app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(projects_router, prefix="/projects", tags=["projects"])
app.include_router(channels_router, prefix="/workspace-channels", tags=["workspace-channels"])
app.include_router(workspace_channel_invites_router, prefix="/workspace-channel-invites", tags=["workspace-channel-invites"])
app.include_router(workspaces_router, prefix="/workspaces", tags=["workspaces"])
app.include_router(ideas_router, prefix="/ideas", tags=["ideas"])
app.include_router(categories_router, prefix="/categories", tags=["categories"])
app.include_router(project_tasks_router, prefix="/project-tasks", tags=["project-tasks"])
app.include_router(project_templates_router, prefix="/project-templates", tags=["project-templates"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])

@app.get("/")
def root():
    return {"message": "FastAPI working from EC2!"}

# WebSocket endpoints for real-time chat
@app.websocket("/ws/workspaces/{workspace_id}/group/{group_id}")
async def websocket_group_chat(
    websocket: WebSocket,
    workspace_id: int,
    group_id: int,
    session: Session = Depends(get_session)
):
    await websocket_group_endpoint(websocket, workspace_id, group_id, session)

@app.websocket("/ws/workspaces/{workspace_id}/dm/{thread_id}")
async def websocket_dm_chat(
    websocket: WebSocket,
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session)
):
    await websocket_dm_endpoint(websocket, workspace_id, thread_id, session)

@app.websocket("/ws/workspaces/{workspace_id}/project/{thread_id}")
async def websocket_project_chat(
    websocket: WebSocket,
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session)
):
    await websocket_project_endpoint(websocket, workspace_id, thread_id, session)

@app.websocket("/ws/workspaces/{workspace_id}/task/{thread_id}")
async def websocket_task_chat(
    websocket: WebSocket,
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session)
):
    await websocket_task_endpoint(websocket, workspace_id, thread_id, session)
