import datetime
import json
import logging
from typing import Any, List, Optional

from sqlmodel import Session, select

from src.notifications.models import Notification


def json_default(obj):
    if isinstance(obj, datetime.datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


async def create_notification(
    session: Session,
    *,
    user_id: Optional[int] = None,
    channel_id: Optional[int] = None,
    is_broadcast: bool = False,
    type: str,
    actor_id: Optional[int] = None,
    object_type: str,
    object_id: int,
    data: Optional[Any] = None
) -> Notification:
    from src.chat.websocket import manager
    notification = Notification(
        user_id=user_id,
        channel_id=channel_id,
        is_broadcast=is_broadcast,
        type=type,
        actor_id=actor_id,
        object_type=object_type,
        object_id=object_id,
        data=data,
        is_read=False,
        created_at=datetime.datetime.now(),
        updated_at=datetime.datetime.now(),
    )
    session.add(notification)
    session.commit()
    session.refresh(notification)

    # Send live notification if user is connected
    if user_id:
        payload = {
            "type": "notification",
            "notification": notification.model_dump()
        }
        try:
            await manager.send_to_user(user_id, json.dumps(payload, default=json_default))
        except Exception as e:
            logging.warning(f"WebSocket notification not sent: user {user_id} not connected. {e}")

    return notification


def get_user_notifications(
    session: Session,
    user_id: int,
    channel_ids: Optional[List[int]] = None,
    limit: int = 50,
    offset: int = 0
) -> List[Notification]:
    from src.chat.websocket import manager
    query = select(Notification).where(
        (Notification.user_id == user_id) |
        (
            (Notification.is_broadcast == True) &
            (Notification.channel_id.in_(channel_ids or []))
        )
    ).order_by(Notification.created_at.desc()).offset(offset).limit(limit)
    return session.exec(query).all()


def mark_notification_as_read(session: Session, notification_id: int, user_id: int) -> Optional[Notification]:
    notification = session.get(Notification, notification_id)
    if notification and notification.user_id == user_id:
        notification.is_read = True
        notification.updated_at = datetime.datetime.now()
        session.add(notification)
        session.commit()
        session.refresh(notification)
        return notification
    return None 