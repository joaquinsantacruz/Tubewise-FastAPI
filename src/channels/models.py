from sqlmodel import SQLModel, Field, Relationship
from typing import Optional
from datetime import datetime


class Channel(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    name: str
    logo: Optional[str] = None

    owner_id: int = Field(foreign_key="user.id")

    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

    # (Opcional) relación con el usuario si querés acceder al dueño desde el modelo
    # owner: Optional["User"] = Relationship(back_populates="channels")
