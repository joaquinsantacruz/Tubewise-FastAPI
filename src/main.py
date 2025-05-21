from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from src.users.router import router as users_router
from src.auth.router import router as auth_router
from src.db import init_db
import os
from dotenv import load_dotenv

load_dotenv()

# Define el contexto de ciclo de vida de la aplicación
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Código que se ejecuta al iniciar la aplicación
    init_db()
    yield
    # Código que se ejecuta al cerrar la aplicación (opcional)
    # Podrías limpiar recursos aquí si es necesario

# Inicialización de la aplicación con el manejador de ciclo de vida
app = FastAPI(lifespan=lifespan)

app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])

origins = os.getenv("CORS_ORIGINS", "").split(",")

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
