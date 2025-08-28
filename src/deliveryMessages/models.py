from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List


class DeliveryMessageBase(SQLModel):
    task_id: int = Field(foreign_key="project_tasks.id")
    user_id: int = Field(foreign_key="users.id")
    message: str
    type: str  # delivery, request_modification, approval, chat

    message: str
    type: str # delivery, request_modification, approval, chat
    
    
class DeliveryMessage(DeliveryMessageBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relaciones
    task: Optional["ProjectTask"] = Relationship(back_populates="delivery_messages")
    user: Optional["User"] = Relationship(back_populates="delivery_messages")
    attachments: List["ProjectTaskAttachment"] = Relationship(back_populates="delivery_message")
    external_links: List["ProjectTaskExternalLink"] = Relationship(back_populates="delivery_message")
    

class DeliveryMessageCreate(DeliveryMessageBase):
    pass


class DeliveryMessageRead(DeliveryMessageBase):
    id: int
    created_at: datetime
    
