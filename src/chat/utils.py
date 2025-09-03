from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlmodel import Session, select

from src.chat.models import (ChatGroup, ChatGroupMessage, ChatProjectMessage,
                             ChatProjectThread, ChatTaskMessage,
                             ChatTaskThread, UnreadCount)
from src.logging_config import get_logger
from src.project_tasks.models import ProjectTask
from src.projects.models import Project
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel


def get_or_create_thread(session: Session, task_id: int) -> ChatTaskThread:
    thread = session.exec(
        select(ChatTaskThread).where(ChatTaskThread.task_id == task_id)
    ).first()

    if not thread:
        thread = ChatTaskThread(task_id=task_id)
        session.add(thread)
        session.commit()
        session.refresh(thread)

    return thread

import json
from src.users.models import User
from src.chat.websocket import manager  

async def create_message(
    session: Session,
    sender_id: int,
    message: str,
    type: str = "chat",
    task_id: int | None = None,
) -> ChatTaskMessage:
    """
    Crea un mensaje de chat asociado a una task y lo broadcastea por WebSocket.
    type puede ser: "chat", "delivery", "request_modification", "approval".
    """

    if not task_id:
        raise ValueError("task_id needed")

    # Asegurar que exista el thread
    thread = get_or_create_thread(session, task_id)

    # Obtener el usuario para nombre y foto
    sender = session.exec(select(User).where(User.id == sender_id)).first()
    if not sender:
        raise ValueError("Sender not found")

    # Crear y guardar mensaje
    db_message = ChatTaskMessage(
        thread_id=thread.id,
        sender_id=sender_id,
        content=message,
        type=type,
        task_id=task_id,
        created_at=datetime.utcnow(),
    )
    session.add(db_message)
    session.commit()
    session.refresh(db_message)

    # Construir payload para frontend
    message_payload = {
        "type": "message",
        "chat_type": "task",
        "thread_id": thread.id,
        "message": {
            "id": db_message.id,
            "sender_id": db_message.sender_id,
            "content": db_message.content,
            "created_at": db_message.created_at.isoformat(),
            "sender_name": sender.name,
            "sender_profile_picture": sender.profile_picture,
            "type": type,
        },
    }

    # Emitir en tiempo real a todos los suscriptores del thread
    await manager.broadcast_to_chat(json.dumps(message_payload), "task", thread.id)

    return db_message


def get_message_with_id(
    session: Session,
    message_id: int
) -> ChatTaskMessage | None:
    """Obtiene un mensaje por su ID."""
    return session.get(ChatTaskMessage, message_id)


def get_last_message_by_type(
    session: Session,
    task_id: int,
    type: str
) -> ChatTaskMessage | None:
    """Obtiene el último mensaje de cierto tipo para una tarea."""
    return (
        session.exec(
            select(ChatTaskMessage)
            .join(ChatTaskThread)
            .where(ChatTaskThread.task_id == task_id, ChatTaskMessage.type == type)
            .order_by(ChatTaskMessage.created_at.desc())
        )
        .first()
    )

# Wrappers específicos (simples alias con type predefinido)
async def create_delivery_message(session: Session, sender_id: int, message: str, task_id: int) -> ChatTaskMessage:
    return await create_message(session, sender_id, message, "delivery", task_id)

async def create_request_modification_message(session: Session, sender_id: int, message: str, task_id: int) -> ChatTaskMessage:
    return await create_message(session, sender_id, message, "request_modification", task_id)

async def create_approval_message(session: Session, sender_id: int, message: str = "Approved", task_id: int | None = None) -> ChatTaskMessage:
    return await create_message(session, sender_id, message, "approval", task_id)

async def create_chat_message(session: Session, sender_id: int, message: str, task_id: int | None = None) -> ChatTaskMessage:
    return await create_message(session, sender_id, message, "chat", task_id)


