from fastapi import FastAPI
from src.users.router import router as users_router
from src.db import init_db

app = FastAPI()

@app.on_event("startup")
def on_startup():
    init_db()

app.include_router(users_router, prefix="/users")

@app.get("/")
def root():
    return {"message": "FastAPI working from EC2!"}
