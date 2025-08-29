from datetime import datetime, timezone
from sqlmodel import Session, select
import asyncio
from src.deliveryMessages.websocket import delivery_manager
from src.deliveryMessages.models import DeliveryMessage, DeliveryMessageRead, DeliveryMessageCreate


def create_message(
    session: Session,
    task_id: int,
    user_id: int,
    message: str,
    type: str,
) -> DeliveryMessage:
    """
    Crea un mensaje de delivery genérico.
    type puede ser: "delivery", "request_modification", "approval", "chat".
    """
    db_message = DeliveryMessage(
        task_id=task_id,
        user_id=user_id,
        message=message,
        type=type,
        created_at=datetime.now(timezone.utc),
    )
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



def get_message_with_id(
    session: Session,
    message_id: int
) -> DeliveryMessage | None:
    """
    Obtiene un DeliveryMessage por su ID.

    Args:
        session (Session): Sesión activa de la base de datos.
        message_id (int): ID del mensaje de entrega.

    Returns:
        DeliveryMessage | None: El mensaje si existe, o None.
    """
    statement = select(DeliveryMessage).where(DeliveryMessage.id == message_id)
    result = session.exec(statement).first()
    return result



def get_last_delivery_message(
    session: Session,
    task_id: int
): 
    delivery_message = session.exec(
        select(DeliveryMessage)
        .where(DeliveryMessage.task_id == task_id, DeliveryMessage.type == "delivery")
        .order_by(DeliveryMessage.created_at.desc())
    ).first()
    
    return delivery_message


def get_last_req_mod_message(
    session: Session,
    task_id: int
): 
    delivery_message = session.exec(
        select(DeliveryMessage)
        .where(DeliveryMessage.task_id == task_id, DeliveryMessage.type == "request_modification")
        .order_by(DeliveryMessage.created_at.desc())
    ).first()
    
    return delivery_message



def create_delivery_message(
    session: Session, task_id: int, user_id: int, message: str
) -> DeliveryMessage:
    """Crea un mensaje tipo 'delivery'."""
    return create_message(session, task_id, user_id, message, "delivery")


def create_request_modification_message(
    session: Session, task_id: int, user_id: int, message: str
) -> DeliveryMessage:
    """Crea un mensaje tipo 'request_modification'."""
    return create_message(session, task_id, user_id, message, "request_modification")


def create_approval_message(
    session: Session, task_id: int, user_id: int, message: str = "Approved"
) -> DeliveryMessage:
    """Crea un mensaje tipo 'approval'."""
    return create_message(session, task_id, user_id, message, "approval")


def create_chat_message(
    session: Session, task_id: int, user_id: int, message: str
) -> DeliveryMessage:
    """Crea un mensaje tipo 'chat'."""
    return create_message(session, task_id, user_id, message, "chat")
