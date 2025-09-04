from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
import asyncio
from src.deliveryMessages.websocket import delivery_manager
from typing import List

from src.db import get_session
from src.users.models import User
from src.deliveryMessages.models import DeliveryMessage, DeliveryMessageCreate, DeliveryMessageRead
from src.project_tasks.models import ProjectTaskAttachment, ProjectTaskExternalLink
from src.auth.utils import get_current_user
router = APIRouter()

@router.post("/", response_model=DeliveryMessageRead)
def create_message(
    message: DeliveryMessageCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
): 
    db_message = DeliveryMessage.model_validate(message)
    session.add(db_message)
    session.commit()
    session.refresh(db_message)
    
    # Broadcast en segundo plano
    
    asyncio.create_task(
        delivery_manager.broadcast(
            db_message.task_id,
            DeliveryMessageRead.model_validate(db_message).dict()
        )
    )
    
    return db_message

@router.get("/task/{task_id}")
def get_messages(
    task_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    messages = session.exec(
        select(DeliveryMessage).where(DeliveryMessage.task_id == task_id)
    ).all()
     
    return {
        "messages": messages,
    }