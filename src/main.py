import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv

# Load environment variables FIRST, before any other imports that might need them
load_dotenv()

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlmodel import Session
from starlette.middleware.sessions import SessionMiddleware

# Import all models to ensure they are registered with SQLModel
import src.models
from src.auth.router import router as auth_router
from src.categories.router import router as categories_router
from src.chat.router import router as chat_router
from src.chat.websocket import websocket_chat_endpoint
from src.db import get_session
from src.ideas.router import router as ideas_router
from src.logging_config import setup_logging
from src.middleware.logging_middleware import (ErrorLoggingMiddleware,
                                               LoggingMiddleware)
from src.middleware.sns_alert import send_sns_alert
from src.notifications.router import router as notifications_router
from src.project_tasks.router import router as project_tasks_router
from src.project_templates.router import router as project_templates_router
from src.projects.router import router as projects_router
from src.template_tasks.router import router as template_tasks_router
from src.users.router import router as users_router
from src.roles.router import router as roles_router
from src.youtube.router import router as yt_router
from src.workspaceChannelInvites.router import \
    router as workspace_channel_invites_router
from src.workspaceChannels.router import router as channels_router
from src.workspaces.router import router as workspaces_router
from src.deliveryMessages.router import router as deliver_messages_router
from src.deliveryMessages.websocket import websocket_delivery_endpoint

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
    version="0.1.0",
    openapi_components={
        "securitySchemes": {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            }
        }
    }
)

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
app.include_router(roles_router, prefix='/roles', tags=["roles"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(projects_router, prefix="/projects", tags=["projects"])
app.include_router(channels_router, prefix="/workspace-channels", tags=["workspace-channels"])
app.include_router(yt_router, prefix="/youtube", tags=["youtube"])
app.include_router(workspace_channel_invites_router, prefix="/workspace-channel-invites", tags=["workspace-channel-invites"])
app.include_router(workspaces_router, prefix="/workspaces", tags=["workspaces"])
app.include_router(ideas_router, prefix="/ideas", tags=["ideas"])
app.include_router(categories_router, prefix="/categories", tags=["categories"])
app.include_router(project_tasks_router, prefix="/project-tasks", tags=["project-tasks"])
app.include_router(project_templates_router, prefix="/project-templates", tags=["project-templates"])
app.include_router(template_tasks_router, prefix="/template-tasks", tags=["template-tasks"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(notifications_router, prefix="/notifications", tags=["notifications"])
app.include_router(deliver_messages_router, prefix="/delivery-messages", tags=["delivery-messages"])

@app.get("/")
def root():
    return {"message": "FastAPI working from EC2!"}

# Single WebSocket endpoint for all chat types
@app.websocket("/ws/workspaces/{workspace_id}/chat")
async def websocket_chat(
    websocket: WebSocket,
    workspace_id: int,
    session: Session = Depends(get_session)
):
    await websocket_chat_endpoint(websocket, workspace_id, session)


@app.websocket("/ws/tasks/{task_id}/delivery")
async def websocket_delivery(
    websocket: WebSocket,
    task_id: int,
    session: Session = Depends(get_session)
):
    await websocket_delivery_endpoint(websocket, task_id, session)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger = logging.getLogger("main")

    if exc.status_code >= int(os.getenv("SLACK_NOTIFICATION_THRESHOLD", "400")):
        message = f"HTTP {exc.status_code} on {request.method} {request.url.path}\nDetail: {exc.detail}"
        try:
            send_sns_alert(message)
        except Exception as e:
            logger.error(f"Failed to send SNS alert: {e}")

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger = logging.getLogger("main")

    message = (
        f"Unhandled Exception on {request.method} {request.url.path}\n"
        f"Error: {type(exc).__name__}: {str(exc)}"
    )

    try:
        send_sns_alert(message)
    except Exception as sns_exc:
        logger.error(f"Failed to send SNS alert for unhandled exception: {sns_exc}")

    logger.error("Unhandled exception", exc_info=True)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )
    
@app.get("/health")
def health_check():
    return {"status": "ok"}