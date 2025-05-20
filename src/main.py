from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.users.router import router as users_router
from src.auth.router import router as auth_router
from src.db import init_db
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

@app.on_event("startup")
def on_startup():
    init_db()

app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(auth_router, tags=["auth"])

origins = [os.getenv("CORS_ORIGINS", "").split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "FastAPI working from EC2!"}
