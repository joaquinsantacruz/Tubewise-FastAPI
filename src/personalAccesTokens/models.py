from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class PersonalAccessToken(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    tokenable_id: int
    tokenable_type: str  # Esto puede ser "User", "Admin", etc.
    
    name: str
    token: str = Field(unique=True, max_length=64)
    abilities: Optional[str] = None  # Podés guardar JSON como string si querés
    
    last_used_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
