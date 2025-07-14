from fastapi import WebSocket, WebSocketDisconnect, WebSocketException, Depends, HTTPException
from sqlmodel import Session, select
from typing import Dict, List, Optional
import json
from datetime import datetime
from src.db import get_session
from src.auth.utils import get_current_user_ws
from src.users.models import User
from src.chat.models import (
    ChatGroup, ChatGroupMessage, ChatDMThread, ChatDMMessage,
    ChatProjectThread, ChatProjectMessage, ChatTaskThread, ChatTaskMessage
)
from src.projects.models import Project
from src.project_tasks.models import ProjectTask
from src.logging_config import get_logger

# Get logger for this module
logger = get_logger(__name__)

class ConnectionManager:
    def __init__(self):
        # Store active connections by user and their subscribed chats
        self.user_connections: Dict[int, WebSocket] = {}
        self.chat_subscriptions: Dict[str, List[int]] = {}  # chat_type:thread_id -> [user_ids]
        self.user_subscriptions: Dict[int, List[str]] = {}  # user_id -> [chat_type:thread_id]
    def disconnect_user(self, user_id: int):
        if user_id in self.user_connections:
            del self.user_connections[user_id]
        if user_id in self.user_subscriptions:
            del self.user_subscriptions[user_id]
        
        # Remove user from all chat subscriptions
        for chat_key, user_ids in list(self.chat_subscriptions.items()):
            if user_id in user_ids:
                user_ids.remove(user_id)
                if not user_ids:
                    del self.chat_subscriptions[chat_key]

    def subscribe_to_chat(self, user_id: int, chat_type: str, thread_id: int):
        """Subscribe a user to a specific chat"""
        chat_key = f"{chat_type}:{thread_id}"
        
        if chat_key not in self.chat_subscriptions:
            self.chat_subscriptions[chat_key] = []
        
        if user_id not in self.chat_subscriptions[chat_key]:
            self.chat_subscriptions[chat_key].append(user_id)
        
        if user_id not in self.user_subscriptions:
            self.user_subscriptions[user_id] = []
        
        if chat_key not in self.user_subscriptions[user_id]:
            self.user_subscriptions[user_id].append(chat_key)

    def unsubscribe_from_chat(self, user_id: int, chat_type: str, thread_id: int):
        """Unsubscribe a user from a specific chat"""
        chat_key = f"{chat_type}:{thread_id}"
        
        if chat_key in self.chat_subscriptions and user_id in self.chat_subscriptions[chat_key]:
            self.chat_subscriptions[chat_key].remove(user_id)
            if not self.chat_subscriptions[chat_key]:
                del self.chat_subscriptions[chat_key]
        
        if user_id in self.user_subscriptions and chat_key in self.user_subscriptions[user_id]:
            self.user_subscriptions[user_id].remove(chat_key)

    async def send_to_user(self, user_id: int, message: str):
        """Send message to a specific user"""
        if user_id in self.user_connections:
            try:
                await self.user_connections[user_id].send_text(message)
            except:
                # Remove dead connection
                self.disconnect_user(user_id)

    async def broadcast_to_chat(self, message: str, chat_type: str, thread_id: int):
        """Broadcast message to all users subscribed to a specific chat"""
        chat_key = f"{chat_type}:{thread_id}"
        if chat_key in self.chat_subscriptions:
            for user_id in self.chat_subscriptions[chat_key][:]:  # Copy list to avoid modification during iteration
                await self.send_to_user(user_id, message)

manager = ConnectionManager()

# Single WebSocket endpoint for all chat types
async def websocket_chat_endpoint(
    websocket: WebSocket,
    workspace_id: int,
    session: Session = Depends(get_session)
):
    # Accept the WebSocket connection first (FastAPI best practice)
    await websocket.accept()
    
    # Authenticate user via WebSocket
    user = await get_current_user_ws(websocket, session)
    if not user:
        # Use WebSocketException for authentication failures (FastAPI best practice)
        raise WebSocketException(code=4001, reason="Authentication failed")

    # Connect user to manager (websocket already accepted)
    manager.user_connections[user.id] = websocket
    manager.user_subscriptions[user.id] = []
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            action = message_data.get("action")
            
            if action == "subscribe":
                # Subscribe to a chat
                chat_type = message_data.get("chat_type")  # "group", "dm", "project", "task"
                thread_id = message_data.get("thread_id")
                
                if not chat_type or not thread_id:
                    await manager.send_to_user(user.id, json.dumps({
                        "type": "error",
                        "message": "Missing chat_type or thread_id"
                    }))
                    continue
                
                # Verify access based on chat type
                has_access = await verify_chat_access(user, chat_type, thread_id, workspace_id, session)
                if not has_access:
                    await manager.send_to_user(user.id, json.dumps({
                        "type": "error",
                        "message": "Access denied to this chat"
                    }))
                    continue
                
                manager.subscribe_to_chat(user.id, chat_type, thread_id)
                await manager.send_to_user(user.id, json.dumps({
                    "type": "subscribed",
                    "chat_type": chat_type,
                    "thread_id": thread_id
                }))
                
            elif action == "unsubscribe":
                # Unsubscribe from a chat
                chat_type = message_data.get("chat_type")
                thread_id = message_data.get("thread_id")
                
                if chat_type and thread_id:
                    manager.unsubscribe_from_chat(user.id, chat_type, thread_id)
                    await manager.send_to_user(user.id, json.dumps({
                        "type": "unsubscribed",
                        "chat_type": chat_type,
                        "thread_id": thread_id
                    }))
                
            elif action == "message":
                # Send a message to a chat
                chat_type = message_data.get("chat_type")
                thread_id = message_data.get("thread_id")
                content = message_data.get("content", "")
                
                if not chat_type or not thread_id or not content:
                    await manager.send_to_user(user.id, json.dumps({
                        "type": "error",
                        "message": "Missing chat_type, thread_id, or content"
                    }))
                    continue
                
                # Verify access
                has_access = await verify_chat_access(user, chat_type, thread_id, workspace_id, session)
                if not has_access:
                    await manager.send_to_user(user.id, json.dumps({
                        "type": "error",
                        "message": "Access denied to this chat"
                    }))
                    continue
                
                # Save message to database
                saved_message = await save_message_to_db(user, chat_type, thread_id, content, session)
                if not saved_message:
                    await manager.send_to_user(user.id, json.dumps({
                        "type": "error",
                        "message": "Failed to save message"
                    }))
                    continue
                
                # Broadcast message to all subscribed users
                message_payload = {
                    "type": "message",
                    "chat_type": chat_type,
                    "thread_id": thread_id,
                    "message": {
                        "id": saved_message.id,
                        "sender_id": saved_message.sender_id,
                        "content": saved_message.content,
                        "created_at": saved_message.created_at.isoformat(),
                        "sender_name": user.name
                    }
                }
                
                await manager.broadcast_to_chat(json.dumps(message_payload), chat_type, thread_id)
                
            elif action == "typing":
                # Send typing indicator
                chat_type = message_data.get("chat_type")
                thread_id = message_data.get("thread_id")
                
                if chat_type and thread_id:
                    typing_payload = {
                        "type": "typing",
                        "chat_type": chat_type,
                        "thread_id": thread_id,
                        "user_id": user.id,
                        "user_name": user.name
                    }
                    await manager.broadcast_to_chat(json.dumps(typing_payload), chat_type, thread_id)
                
    except WebSocketDisconnect:
        manager.disconnect_user(user.id)
    except WebSocketException as e:
        logger.error(f"WebSocket exception: {e}")
        manager.disconnect_user(user.id)
    except Exception as e:
        logger.error(f"Unexpected error in WebSocket: {e}")
        manager.disconnect_user(user.id)

async def verify_chat_access(user: User, chat_type: str, thread_id: int, workspace_id: int, session: Session) -> bool:
    """Verify user has access to the specified chat"""
    if chat_type == "group":
        group = session.exec(select(ChatGroup).where(
            (ChatGroup.id == thread_id) & (ChatGroup.workspace_id == workspace_id)
        )).first()
        return group is not None
    
    elif chat_type == "dm":
        thread = session.exec(select(ChatDMThread).where(
            (ChatDMThread.id == thread_id) & 
            (ChatDMThread.workspace_id == workspace_id) &
            ((ChatDMThread.user1_id == user.id) | (ChatDMThread.user2_id == user.id))
        )).first()
        return thread is not None
    
    elif chat_type == "project":
        thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
        if not thread:
            return False
        
        project = session.exec(select(Project).where(Project.id == thread.project_id)).first()
        if not project:
            return False
        
        # Check if user has access to the project's channel
        from src.chat.router import check_user_channel_access
        return check_user_channel_access(user.id, project.channel_id, session)
    
    elif chat_type == "task":
        thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
        if not thread:
            return False
        
        task = session.exec(select(ProjectTask).where(ProjectTask.id == thread.task_id)).first()
        if not task:
            return False
        
        project = session.exec(select(Project).where(Project.id == task.project_id)).first()
        if not project:
            return False
        
        # Check if user has access to the project's channel OR is the task assignee
        from src.chat.router import check_user_channel_access
        has_channel_access = check_user_channel_access(user.id, project.channel_id, session)
        is_assignee = task.assignee_id == user.id
        return has_channel_access or is_assignee
    
    return False

async def save_message_to_db(user: User, chat_type: str, thread_id: int, content: str, session: Session):
    """Save message to appropriate database table"""
    try:
        if chat_type == "group":
            message = ChatGroupMessage(
                group_id=thread_id,
                sender_id=user.id,
                content=content
            )
        elif chat_type == "dm":
            message = ChatDMMessage(
                thread_id=thread_id,
                sender_id=user.id,
                content=content
            )
        elif chat_type == "project":
            message = ChatProjectMessage(
                thread_id=thread_id,
                sender_id=user.id,
                content=content
            )
        elif chat_type == "task":
            message = ChatTaskMessage(
                thread_id=thread_id,
                sender_id=user.id,
                content=content
            )
        else:
            return None
        
        session.add(message)
        session.commit()
        session.refresh(message)
        return message
    except Exception as e:
        session.rollback()
        return None 