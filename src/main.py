from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from src.users.router import router as users_router
from src.auth.router import router as auth_router
from src.workspaceChannels.router import router as channels_router
from src.projects.router import router as projects_router
from src.tags.router import router as tags_router
from src.ideas.router import router as ideas_router
# from src.db import init_db
import os
from dotenv import load_dotenv
from starlette.middleware.sessions import SessionMiddleware
from src.tasks.models import Task

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # init_db()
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

app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(channels_router, prefix="/channels", tags=["channels"])
app.include_router(projects_router, prefix="/projects", tags=["projects"])
app.include_router(tags_router, prefix="/tags", tags=["tags"])
app.include_router(ideas_router, prefix="/ideas", tags=["ideas"])

@app.get("/")
def root():
    return {"message": "FastAPI working from EC2!"}
