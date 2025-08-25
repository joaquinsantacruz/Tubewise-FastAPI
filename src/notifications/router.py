from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlmodel import Session, select

from src.auth.utils import get_current_user
from src.db import get_session
from src.notifications.models import Notification
from src.notifications.service import (get_user_notifications,
                                       mark_notification_as_read)
from src.users.models import User
from src.workspaceChannels.models import ChannelUser

router = APIRouter(tags=["notifications"])

# Request/Response Models
class NotificationCreate(BaseModel):
    type: str
    object_type: str
    object_id: int
    user_id: Optional[int] = None
    channel_id: Optional[int] = None
    is_broadcast: bool = False
    actor_id: Optional[int] = None
    data: Optional[dict] = None

class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    user_id: Optional[int]
    channel_id: Optional[int]
    is_broadcast: bool
    type: str
    actor_id: Optional[int]
    object_type: str
    object_id: int
    data: Optional[dict]
    is_read: bool
    created_at: datetime
    updated_at: datetime

class NotificationListResponse(BaseModel):
    notifications: List[NotificationResponse]
    total: int
    unread_count: int

class MarkReadRequest(BaseModel):
    notification_ids: List[int]

class MarkReadResponse(BaseModel):
    updated_count: int
    unread_count: int

def get_user_channel_ids(user_id: int, session: Session) -> List[int]:
    """Get all channel IDs that the user is a member of"""
    user_channels = session.exec(
        select(ChannelUser).where(ChannelUser.user_id == user_id)
    ).all()
    return [uc.channel_id for uc in user_channels]

@router.get("/", response_model=NotificationListResponse)
def get_notifications(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    unread_only: bool = Query(False),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get notifications for the current user"""
    offset = (page - 1) * limit
    
    # Get user's channel IDs for broadcast notifications
    channel_ids = get_user_channel_ids(current_user.id, session)
    
    notifications = get_user_notifications(
        session=session,
        user_id=current_user.id,
        channel_ids=channel_ids,
        limit=limit,
        offset=offset
    )
    
    # Filter out read notifications (is_read = true)
    notifications = [n for n in notifications if not n.is_read]
    
    # Filter unread if requested (this is now redundant but kept for consistency)
    if unread_only:
        notifications = [n for n in notifications if not n.is_read]
    
    # Get total count of unread notifications only
    total_query = select(Notification).where(
        (
            (Notification.user_id == current_user.id) |
            (
                (Notification.is_broadcast == True) &
                (Notification.channel_id.in_(channel_ids))
            )
        ) &
        (Notification.is_read == False)
    )
    total = len(session.exec(total_query).all())
    
    # Get unread count
    unread_query = select(Notification).where(
        (Notification.user_id == current_user.id) &
        (Notification.is_read == False)
    )
    unread_count = len(session.exec(unread_query).all())
    
    return NotificationListResponse(
        notifications=[NotificationResponse.model_validate(n.model_dump()) for n in notifications],
        total=total,
        unread_count=unread_count
    )

@router.post("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(
    notification_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Mark a specific notification as read"""
    notification = mark_notification_as_read(session, notification_id, current_user.id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return NotificationResponse.model_validate(notification.model_dump())

@router.post("/mark-read", response_model=MarkReadResponse)
def mark_notifications_read(
    request: MarkReadRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Mark multiple notifications as read"""
    updated_count = 0
    
    for notification_id in request.notification_ids:
        notification = mark_notification_as_read(session, notification_id, current_user.id)
        if notification:
            updated_count += 1
    
    # Get updated unread count
    unread_query = select(Notification).where(
        (Notification.user_id == current_user.id) &
        (Notification.is_read == False)
    )
    unread_count = len(session.exec(unread_query).all())
    
    return MarkReadResponse(
        updated_count=updated_count,
        unread_count=unread_count
    )

@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Delete a notification (only if owned by user)"""
    notification = session.get(Notification, notification_id)
    if not notification or notification.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    session.delete(notification)
    session.commit()
    
    return {"message": "Notification deleted"}

@router.post("/mark-all-read", response_model=MarkReadResponse)
def mark_all_notifications_read(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Mark all notifications as read for the current user"""
    # Update all unread notifications for the user
    unread_notifications = session.exec(
        select(Notification).where(
            (Notification.user_id == current_user.id) &
            (Notification.is_read == False)
        )
    ).all()
    
    updated_count = 0
    for notification in unread_notifications:
        notification.is_read = True
        notification.updated_at = datetime.now()
        updated_count += 1
    
    session.commit()
    
    return MarkReadResponse(
        updated_count=updated_count,
        unread_count=0
    )

@router.get("/unread-count")
def get_unread_count(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get the count of unread notifications for the current user"""
    unread_query = select(Notification).where(
        (Notification.user_id == current_user.id) &
        (Notification.is_read == False)
    )
    unread_count = len(session.exec(unread_query).all())
    
    return {"unread_count": unread_count} 