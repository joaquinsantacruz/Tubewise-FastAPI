from fastapi import WebSocket, WebSocketDisconnect, Depends, HTTPException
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

class ConnectionManager:
    def __init__(self):
        # Store active connections by type and ID
        self.group_connections: Dict[int, List[WebSocket]] = {}
        self.dm_connections: Dict[int, List[WebSocket]] = {}
        self.project_connections: Dict[int, List[WebSocket]] = {}
        self.task_connections: Dict[int, List[WebSocket]] = {}
        self.user_connections: Dict[int, WebSocket] = {}  # Map user_id to their active connection

    async def connect_group(self, websocket: WebSocket, group_id: int, user_id: int):
        await websocket.accept()
        if group_id not in self.group_connections:
            self.group_connections[group_id] = []
        self.group_connections[group_id].append(websocket)
        self.user_connections[user_id] = websocket

    async def connect_dm(self, websocket: WebSocket, thread_id: int, user_id: int):
        await websocket.accept()
        if thread_id not in self.dm_connections:
            self.dm_connections[thread_id] = []
        self.dm_connections[thread_id].append(websocket)
        self.user_connections[user_id] = websocket

    async def connect_project(self, websocket: WebSocket, thread_id: int, user_id: int):
        await websocket.accept()
        if thread_id not in self.project_connections:
            self.project_connections[thread_id] = []
        self.project_connections[thread_id].append(websocket)
        self.user_connections[user_id] = websocket

    async def connect_task(self, websocket: WebSocket, thread_id: int, user_id: int):
        await websocket.accept()
        if thread_id not in self.task_connections:
            self.task_connections[thread_id] = []
        self.task_connections[thread_id].append(websocket)
        self.user_connections[user_id] = websocket

    def disconnect(self, websocket: WebSocket, user_id: int):
        # Remove from all connection lists
        for connections in [self.group_connections, self.dm_connections, self.project_connections, self.task_connections]:
            for thread_id, conns in list(connections.items()):
                if websocket in conns:
                    conns.remove(websocket)
                    if not conns:
                        del connections[thread_id]
        
        # Remove from user connections
        if user_id in self.user_connections:
            del self.user_connections[user_id]

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast_to_group(self, message: str, group_id: int):
        if group_id in self.group_connections:
            for connection in self.group_connections[group_id]:
                try:
                    await connection.send_text(message)
                except:
                    # Remove dead connections
                    self.group_connections[group_id].remove(connection)

    async def broadcast_to_dm(self, message: str, thread_id: int):
        if thread_id in self.dm_connections:
            for connection in self.dm_connections[thread_id]:
                try:
                    await connection.send_text(message)
                except:
                    # Remove dead connections
                    self.dm_connections[thread_id].remove(connection)

    async def broadcast_to_project(self, message: str, thread_id: int):
        if thread_id in self.project_connections:
            for connection in self.project_connections[thread_id]:
                try:
                    await connection.send_text(message)
                except:
                    # Remove dead connections
                    self.project_connections[thread_id].remove(connection)

    async def broadcast_to_task(self, message: str, thread_id: int):
        if thread_id in self.task_connections:
            for connection in self.task_connections[thread_id]:
                try:
                    await connection.send_text(message)
                except:
                    # Remove dead connections
                    self.task_connections[thread_id].remove(connection)

manager = ConnectionManager()

# WebSocket endpoint for group chat
async def websocket_group_endpoint(
    websocket: WebSocket,
    workspace_id: int,
    group_id: int,
    session: Session = Depends(get_session)
):
    # Authenticate user via WebSocket
    user = await get_current_user_ws(websocket, session)
    if not user:
        await websocket.close(code=4001, reason="Authentication failed")
        return

    # Verify group exists and user has access
    group = session.exec(select(ChatGroup).where(
        (ChatGroup.id == group_id) & (ChatGroup.workspace_id == workspace_id)
    )).first()
    
    if not group:
        await websocket.close(code=4004, reason="Group not found")
        return

    await manager.connect_group(websocket, group_id, user.id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data.get("type") == "message":
                content = message_data.get("content", "")
                
                # Save message to database
                new_message = ChatGroupMessage(
                    group_id=group_id,
                    sender_id=user.id,
                    content=content
                )
                session.add(new_message)
                session.commit()
                session.refresh(new_message)
                
                # Broadcast message to all connected users
                message_payload = {
                    "type": "message",
                    "id": new_message.id,
                    "sender_id": new_message.sender_id,
                    "content": new_message.content,
                    "created_at": new_message.created_at.isoformat(),
                    "sender_name": user.name
                }
                
                await manager.broadcast_to_group(json.dumps(message_payload), group_id)
                
            elif message_data.get("type") == "typing":
                # Broadcast typing indicator
                typing_payload = {
                    "type": "typing",
                    "user_id": user.id,
                    "user_name": user.name
                }
                await manager.broadcast_to_group(json.dumps(typing_payload), group_id)
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user.id)

# WebSocket endpoint for direct messages
async def websocket_dm_endpoint(
    websocket: WebSocket,
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session)
):
    # Authenticate user via WebSocket
    user = await get_current_user_ws(websocket, session)
    if not user:
        await websocket.close(code=4001, reason="Authentication failed")
        return

    # Verify thread exists and user has access
    thread = session.exec(select(ChatDMThread).where(
        (ChatDMThread.id == thread_id) & 
        (ChatDMThread.workspace_id == workspace_id) &
        ((ChatDMThread.user1_id == user.id) | (ChatDMThread.user2_id == user.id))
    )).first()
    
    if not thread:
        await websocket.close(code=4004, reason="Thread not found or access denied")
        return

    await manager.connect_dm(websocket, thread_id, user.id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data.get("type") == "message":
                content = message_data.get("content", "")
                
                # Save message to database
                new_message = ChatDMMessage(
                    thread_id=thread_id,
                    sender_id=user.id,
                    content=content
                )
                session.add(new_message)
                session.commit()
                session.refresh(new_message)
                
                # Broadcast message to all connected users
                message_payload = {
                    "type": "message",
                    "id": new_message.id,
                    "sender_id": new_message.sender_id,
                    "content": new_message.content,
                    "created_at": new_message.created_at.isoformat(),
                    "sender_name": user.name
                }
                
                await manager.broadcast_to_dm(json.dumps(message_payload), thread_id)
                
            elif message_data.get("type") == "typing":
                # Broadcast typing indicator
                typing_payload = {
                    "type": "typing",
                    "user_id": user.id,
                    "user_name": user.name
                }
                await manager.broadcast_to_dm(json.dumps(typing_payload), thread_id)
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user.id)

# WebSocket endpoint for project chat
async def websocket_project_endpoint(
    websocket: WebSocket,
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session)
):
    # Authenticate user via WebSocket
    user = await get_current_user_ws(websocket, session)
    if not user:
        await websocket.close(code=4001, reason="Authentication failed")
        return

    # Verify thread exists
    thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
    
    if not thread:
        await websocket.close(code=4004, reason="Thread not found")
        return

    await manager.connect_project(websocket, thread_id, user.id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data.get("type") == "message":
                content = message_data.get("content", "")
                
                # Save message to database
                new_message = ChatProjectMessage(
                    thread_id=thread_id,
                    sender_id=user.id,
                    content=content
                )
                session.add(new_message)
                session.commit()
                session.refresh(new_message)
                
                # Broadcast message to all connected users
                message_payload = {
                    "type": "message",
                    "id": new_message.id,
                    "sender_id": new_message.sender_id,
                    "content": new_message.content,
                    "created_at": new_message.created_at.isoformat(),
                    "sender_name": user.name
                }
                
                await manager.broadcast_to_project(json.dumps(message_payload), thread_id)
                
            elif message_data.get("type") == "typing":
                # Broadcast typing indicator
                typing_payload = {
                    "type": "typing",
                    "user_id": user.id,
                    "user_name": user.name
                }
                await manager.broadcast_to_project(json.dumps(typing_payload), thread_id)
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user.id)

# WebSocket endpoint for task chat
async def websocket_task_endpoint(
    websocket: WebSocket,
    workspace_id: int,
    thread_id: int,
    session: Session = Depends(get_session)
):
    # Authenticate user via WebSocket
    user = await get_current_user_ws(websocket, session)
    if not user:
        await websocket.close(code=4001, reason="Authentication failed")
        return

    # Verify thread exists
    thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
    
    if not thread:
        await websocket.close(code=4004, reason="Thread not found")
        return

    await manager.connect_task(websocket, thread_id, user.id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data.get("type") == "message":
                content = message_data.get("content", "")
                
                # Save message to database
                new_message = ChatTaskMessage(
                    thread_id=thread_id,
                    sender_id=user.id,
                    content=content
                )
                session.add(new_message)
                session.commit()
                session.refresh(new_message)
                
                # Broadcast message to all connected users
                message_payload = {
                    "type": "message",
                    "id": new_message.id,
                    "sender_id": new_message.sender_id,
                    "content": new_message.content,
                    "created_at": new_message.created_at.isoformat(),
                    "sender_name": user.name
                }
                
                await manager.broadcast_to_task(json.dumps(message_payload), thread_id)
                
            elif message_data.get("type") == "typing":
                # Broadcast typing indicator
                typing_payload = {
                    "type": "typing",
                    "user_id": user.id,
                    "user_name": user.name
                }
                await manager.broadcast_to_task(json.dumps(typing_payload), thread_id)
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user.id) 