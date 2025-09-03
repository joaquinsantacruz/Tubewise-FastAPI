from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List


class DeliveryMessageBase(SQLModel):
    message: str
    type: str  # delivery, request_modification, approval, chat

    
    
class DeliveryMessage(DeliveryMessageBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relaciones

    

class DeliveryMessageCreate(DeliveryMessageBase):
    pass


class DeliveryMessageRead(DeliveryMessageBase):
    id: int
    created_at: datetime
    
