from fastapi import WebSocket, WebSocketDisconnect, WebSocketException, Depends, HTTPException
from sqlmodel import Session, select
from typing import Dict, List, Optional
import json
import asyncio
import time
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

# Message limits configuration
MESSAGE_SIZE_LIMIT = 10000  # 10KB maximum message size
MESSAGE_LENGTH_LIMIT = 5000  # 5000 characters maximum
RATE_LIMIT_MESSAGES = 10  # Maximum messages per minute per user
RATE_LIMIT_WINDOW = 60  # Rate limit window in seconds

class MessageRateLimiter:
    def __init__(self):
        self.user_message_times: Dict[int, List[float]] = {}
    
    def is_rate_limited(self, user_id: int) -> bool:
        """Check if user is rate limited"""
        current_time = time.time()
        
        if user_id not in self.user_message_times:
            self.user_message_times[user_id] = []
        
        # Remove old timestamps outside the window
        self.user_message_times[user_id] = [
            timestamp for timestamp in self.user_message_times[user_id]
            if current_time - timestamp < RATE_LIMIT_WINDOW
        ]
        
        # Check if user has exceeded rate limit
        if len(self.user_message_times[user_id]) >= RATE_LIMIT_MESSAGES:
            return True
        
        return False
    
    def record_message(self, user_id: int):
        """Record a message for rate limiting"""
        current_time = time.time()
        
        if user_id not in self.user_message_times:
            self.user_message_times[user_id] = []
        
        self.user_message_times[user_id].append(current_time)
    
    def get_remaining_messages(self, user_id: int) -> int:
        """Get remaining messages for user in current window"""
        current_time = time.time()
        
        if user_id not in self.user_message_times:
            return RATE_LIMIT_MESSAGES
        
        # Count messages in current window
        recent_messages = len([
            timestamp for timestamp in self.user_message_times[user_id]
            if current_time - timestamp < RATE_LIMIT_WINDOW
        ])
        
        return max(0, RATE_LIMIT_MESSAGES - recent_messages)

# Global rate limiter
rate_limiter = MessageRateLimiter()

def validate_message(content: str, user_id: int) -> tuple[bool, str]:
    """
    Validate message content and rate limits
    Returns: (is_valid, error_message)
    """
    # Check message length
    if len(content) > MESSAGE_LENGTH_LIMIT:
        return False, f"Message too long. Maximum {MESSAGE_LENGTH_LIMIT} characters allowed."
    
    # Check message size (in bytes)
    content_bytes = content.encode('utf-8')
    if len(content_bytes) > MESSAGE_SIZE_LIMIT:
        return False, f"Message too large. Maximum {MESSAGE_SIZE_LIMIT} bytes allowed."
    
    # Check for empty or whitespace-only messages
    if not content.strip():
        return False, "Message cannot be empty."
    
    # Check rate limiting
    if rate_limiter.is_rate_limited(user_id):
        remaining = rate_limiter.get_remaining_messages(user_id)
        return False, f"Rate limit exceeded. You can send {remaining} more messages in the next minute."
    
    return True, ""

def sanitize_message(content: str) -> str:
    """Sanitize message content"""
    # Remove excessive whitespace
    content = ' '.join(content.split())
    
    # Truncate if still too long
    if len(content) > MESSAGE_LENGTH_LIMIT:
        content = content[:MESSAGE_LENGTH_LIMIT] + "..."
    
    return content

def get_message_limits() -> dict:
    """Get message limits for frontend display"""
    return {
        "max_length": MESSAGE_LENGTH_LIMIT,
        "max_size_bytes": MESSAGE_SIZE_LIMIT,
        "rate_limit_messages": RATE_LIMIT_MESSAGES,
        "rate_limit_window_seconds": RATE_LIMIT_WINDOW
    }

class CacheManager:
    def __init__(self):
        self.user_cache: Dict[int, tuple] = {}
        self.access_cache: Dict[str, tuple] = {}
        self.cache_ttl = 300  # 5 minutes cache TTL
    
    def get_user(self, user_id: int) -> Optional[User]:
        """Get cached user data"""
        if user_id in self.user_cache:
            user_data, timestamp = self.user_cache[user_id]
            if time.time() - timestamp < self.cache_ttl:
                return user_data
            else:
                del self.user_cache[user_id]
        return None
    
    def cache_user(self, user: User):
        """Cache user data"""
        self.user_cache[user.id] = (user, time.time())
    
    def get_access(self, cache_key: str) -> Optional[bool]:
        """Get cached access result"""
        if cache_key in self.access_cache:
            has_access, timestamp = self.access_cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                return has_access
            else:
                del self.access_cache[cache_key]
        
        return None
    
    def cache_access(self, cache_key: str, has_access: bool):
        """Cache access result"""
        self.access_cache[cache_key] = (has_access, time.time())
    
    def clear_expired(self):
        """Clear expired cache entries"""
        current_time = time.time()
        
        # Clear expired user cache
        expired_users = [
            user_id for user_id, (_, timestamp) in self.user_cache.items()
            if current_time - timestamp >= self.cache_ttl
        ]
        for user_id in expired_users:
            del self.user_cache[user_id]
        
        # Clear expired access cache
        expired_access = [
            cache_key for cache_key, (_, timestamp) in self.access_cache.items()
            if current_time - timestamp >= self.cache_ttl
        ]
        for cache_key in expired_access:
            del self.access_cache[cache_key]

# Global cache manager
cache_manager = CacheManager()

# Background task for cache cleanup
async def cache_cleanup_task():
    """Background task to clean up expired cache entries and stale connections"""
    while True:
        try:
            # Clean up expired cache entries
            cache_manager.clear_expired()
            
            # Clean up stale connections
            stale_count = manager.cleanup_stale_connections()
            if stale_count > 0:
                logger.info(f"Cleaned up {stale_count} stale connections")
            
            await asyncio.sleep(60)  # Clean up every minute
        except Exception as e:
            logger.error(f"Error in cache cleanup task: {e}")
            await asyncio.sleep(60)

# Start cache cleanup task
cache_cleanup_running = False

def start_cache_cleanup():
    """Start the cache cleanup background task"""
    global cache_cleanup_running
    if not cache_cleanup_running:
        cache_cleanup_running = True
        asyncio.create_task(cache_cleanup_task())

class ConnectionManager:
    def __init__(self):
        # Store active connections by user and their subscribed chats
        self.user_connections: Dict[int, WebSocket] = {}
        self.chat_subscriptions: Dict[str, set] = {}  # chat_type:thread_id -> {user_ids}
        self.user_subscriptions: Dict[int, set] = {}  # user_id -> {chat_type:thread_id}
        self.connection_heartbeats: Dict[int, float] = {}  # user_id -> last_heartbeat_time
        self.heartbeat_timeout = 300  # 5 minutes timeout
        

    
    def disconnect_user(self, user_id: int):
        """Safely disconnect a user and clean up resources"""
        try:
            if user_id in self.user_connections:
                del self.user_connections[user_id]
            if user_id in self.user_subscriptions:
                del self.user_subscriptions[user_id]
            if user_id in self.connection_heartbeats:
                del self.connection_heartbeats[user_id]
            
            # Remove user from all chat subscriptions
            for chat_key, user_ids in list(self.chat_subscriptions.items()):
                if user_id in user_ids:
                    user_ids.discard(user_id)  # Use discard instead of remove
                    if not user_ids:
                        del self.chat_subscriptions[chat_key]
            
            logger.info(f"User {user_id} disconnected and cleaned up")
            
        except Exception as e:
            logger.error(f"Error disconnecting user {user_id}: {e}")

    def update_heartbeat(self, user_id: int):
        """Update heartbeat timestamp for a user"""
        self.connection_heartbeats[user_id] = time.time()

    def cleanup_stale_connections(self):
        """Clean up connections that haven't sent heartbeat in timeout period"""
        current_time = time.time()
        stale_users = []
        
        for user_id, last_heartbeat in self.connection_heartbeats.items():
            if current_time - last_heartbeat > self.heartbeat_timeout:
                stale_users.append(user_id)
        
        for user_id in stale_users:
            logger.warning(f"Cleaning up stale connection for user {user_id}")
            self.disconnect_user(user_id)
        
        return len(stale_users)

    def subscribe_to_chat(self, user_id: int, chat_type: str, thread_id: int):
        """Subscribe a user to a specific chat"""
        try:
            chat_key = f"{chat_type}:{thread_id}"
            
            if chat_key not in self.chat_subscriptions:
                self.chat_subscriptions[chat_key] = set()
            
            self.chat_subscriptions[chat_key].add(user_id)  # Use add instead of append
            
            if user_id not in self.user_subscriptions:
                self.user_subscriptions[user_id] = set()
            
            self.user_subscriptions[user_id].add(chat_key)  # Use add instead of append
        except Exception as e:
            logger.error(f"Error subscribing user {user_id} to chat {chat_type}:{thread_id}: {e}")

    def unsubscribe_from_chat(self, user_id: int, chat_type: str, thread_id: int):
        """Unsubscribe a user from a specific chat"""
        try:
            chat_key = f"{chat_type}:{thread_id}"
            
            if chat_key in self.chat_subscriptions and user_id in self.chat_subscriptions[chat_key]:
                self.chat_subscriptions[chat_key].discard(user_id)  # Use discard instead of remove
                if not self.chat_subscriptions[chat_key]:
                    del self.chat_subscriptions[chat_key]
            
            if user_id in self.user_subscriptions and chat_key in self.user_subscriptions[user_id]:
                self.user_subscriptions[user_id].discard(chat_key)  # Use discard instead of remove
        except Exception as e:
            logger.error(f"Error unsubscribing user {user_id} from chat {chat_type}:{thread_id}: {e}")

    async def send_to_user(self, user_id: int, message: str):
        """Send message to a specific user with timeout"""
        if user_id in self.user_connections and self.user_connections[user_id]:
            try:
                # Add timeout to prevent hanging
                await asyncio.wait_for(
                    self.user_connections[user_id].send_text(message),
                    timeout=5.0
                )
                # Update heartbeat on successful send
                self.update_heartbeat(user_id)
            except asyncio.TimeoutError:
                logger.warning(f"Timeout sending message to user {user_id}")
                self.disconnect_user(user_id)
            except Exception as e:
                logger.error(f"Error sending message to user {user_id}: {e}")
                self.disconnect_user(user_id)
        else:
            logger.warning(f"User {user_id} not connected or connection is None")

    async def broadcast_to_chat(self, message: str, chat_type: str, thread_id: int):
        """Broadcast message to all users subscribed to a specific chat"""
        try:
            chat_key = f"{chat_type}:{thread_id}"
            
            if chat_key in self.chat_subscriptions:
                # Create tasks for all sends to run concurrently
                tasks = []
                for user_id in list(self.chat_subscriptions[chat_key]):  # Convert set to list for iteration
                    task = asyncio.create_task(self.send_to_user(user_id, message))
                    tasks.append(task)
                
                # Wait for all sends to complete with timeout
                if tasks:
                    await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=10.0)
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            logger.error(f"Error broadcasting message to chat {chat_type}:{thread_id}: {e}")


manager = ConnectionManager()

async def verify_chat_access_cached(user: User, chat_type: str, thread_id: int, workspace_id: int, session: Session) -> bool:
    """Cached version of access verification"""
    cache_key = f"{user.id}:{chat_type}:{thread_id}:{workspace_id}"
    
    # Check cache first
    cached_result = cache_manager.get_access(cache_key)
    if cached_result is not None:
        return cached_result
    
    # Perform verification
    has_access = await verify_chat_access(user, chat_type, thread_id, workspace_id, session)
    
    # Cache result
    cache_manager.cache_access(cache_key, has_access)
    
    return has_access

# Single WebSocket endpoint for all chat types
async def websocket_chat_endpoint(
    websocket: WebSocket,
    workspace_id: int,
    session: Session = Depends(get_session)
):
    user = None
    try:
        # Start cache cleanup task if not already running
        start_cache_cleanup()
        
        # Accept the WebSocket connection first (FastAPI best practice)
        await websocket.accept()
        
        # Authenticate user via WebSocket with timeout
        try:
            user = await asyncio.wait_for(
                get_current_user_ws(websocket, session),
                timeout=10.0
            )
        except asyncio.TimeoutError:
            logger.error("WebSocket authentication timeout")
            await websocket.close(code=4001, reason="Authentication timeout")
            return
        except Exception as e:
            logger.error(f"WebSocket authentication error: {e}")
            await websocket.close(code=4001, reason="Authentication failed")
            return
        
        if not user:
            # Use WebSocketException for authentication failures (FastAPI best practice)
            await websocket.close(code=4001, reason="Authentication failed")
            return

        # Cache user data
        cache_manager.cache_user(user)

        # Connect user to manager (websocket already accepted)
        manager.user_connections[user.id] = websocket
        manager.user_subscriptions[user.id] = set()
        manager.update_heartbeat(user.id) # Initialize heartbeat
        
        logger.info(f"User {user.id} connected to WebSocket")
        
        # Main message loop with timeout
        while True:
            try:
                # Add timeout to prevent hanging on receive
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=300.0  # 5 minutes timeout for inactivity
                )
                
                message_data = json.loads(data)
                action = message_data.get("action")
                
                # Update heartbeat for any message received
                manager.update_heartbeat(user.id)
                
                if action == "subscribe":
                    # Subscribe to a chat
                    chat_type = message_data.get("chat_type")  # "group", "dm", "project", "task"
                    thread_id = message_data.get("thread_id")
                    
                    # Convert thread_id to int if it's a string
                    try:
                        thread_id = int(thread_id) if thread_id is not None else None
                    except (ValueError, TypeError):
                        thread_id = None
                    
                    if not chat_type or not thread_id:
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": "Missing chat_type or thread_id"
                        }))
                        continue
                    
                    # Verify access based on chat type with timeout and caching
                    try:
                        has_access = await asyncio.wait_for(
                            verify_chat_access_cached(user, chat_type, thread_id, workspace_id, session),
                            timeout=5.0
                        )
                    except asyncio.TimeoutError:
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": "Access verification timeout"
                        }))
                        continue
                    
                    if not has_access:
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": "Access denied to this chat"
                        }))
                        continue
                    
                    manager.subscribe_to_chat(user.id, chat_type, thread_id)
                    
                    # Send confirmation with current subscription state
                    chat_key = f"{chat_type}:{thread_id}"
                    subscribed_users = manager.chat_subscriptions.get(chat_key, set())
                    await manager.send_to_user(user.id, json.dumps({
                        "type": "subscribed",
                        "chat_type": chat_type,
                        "thread_id": thread_id,
                        "subscribed_users": list(subscribed_users) # Convert set to list for JSON
                    }))
                    
                elif action == "unsubscribe":
                    # Unsubscribe from a chat
                    chat_type = message_data.get("chat_type")
                    thread_id = message_data.get("thread_id")
                    
                    # Convert thread_id to int if it's a string
                    try:
                        thread_id = int(thread_id) if thread_id is not None else None
                    except (ValueError, TypeError):
                        thread_id = None
                    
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
                    
                    # Convert thread_id to int if it's a string
                    try:
                        thread_id = int(thread_id) if thread_id is not None else None
                    except (ValueError, TypeError):
                        thread_id = None
                    
                    # Add debugging for message parameters
                    logger.info(f"WebSocket message attempt: user_id={user.id}, chat_type={chat_type}, thread_id={thread_id}, workspace_id={workspace_id}")
                    
                    if not chat_type or not thread_id or not content:
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": "Missing chat_type, thread_id, or content"
                        }))
                        continue
                    
                    # Verify access with timeout and caching
                    try:
                        has_access = await asyncio.wait_for(
                            verify_chat_access_cached(user, chat_type, thread_id, workspace_id, session),
                            timeout=5.0
                        )
                    except asyncio.TimeoutError:
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": "Access verification timeout"
                        }))
                        continue
                    
                    if not has_access:
                        logger.warning(f"Access denied to chat: user_id={user.id}, chat_type={chat_type}, thread_id={thread_id}, workspace_id={workspace_id}")
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": "Access denied to this chat"
                        }))
                        continue
                    
                    # Validate message
                    is_valid, error_message = validate_message(content, user.id)
                    if not is_valid:
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": error_message
                        }))
                        continue

                    # Sanitize message content
                    sanitized_content = sanitize_message(content)

                    # Save message to database with timeout
                    try:
                        saved_message = await asyncio.wait_for(
                            save_message_to_db(user, chat_type, thread_id, sanitized_content, session),
                            timeout=10.0
                        )
                    except asyncio.TimeoutError:
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": "Message save timeout"
                        }))
                        continue
                    
                    if not saved_message:
                        await manager.send_to_user(user.id, json.dumps({
                            "type": "error",
                            "message": "Failed to save message"
                        }))
                        continue
                    
                    # Record message for rate limiting after successful save
                    rate_limiter.record_message(user.id)
                    
                    # Broadcast message to all subscribed users
                    message_payload = {
                        "type": "message",
                        "chat_type": chat_type,
                        "thread_id": thread_id,
                        "message": {
                            "id": saved_message.id,
                            "sender_id": saved_message.sender_id,
                            "content": sanitized_content,  # Use sanitized content
                            "created_at": saved_message.created_at.isoformat(),
                            "sender_name": user.name,
                            "sender_profile_picture": user.profile_picture
                        }
                    }
                    
                    # Ensure sender is subscribed to the chat
                    chat_key = f"{chat_type}:{thread_id}"
                    if chat_key not in manager.chat_subscriptions:
                        manager.chat_subscriptions[chat_key] = set()
                    manager.chat_subscriptions[chat_key].add(user.id)
                    
                    # Track message processing
                    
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
                
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                try:
                    await websocket.send_text(json.dumps({"type": "ping"}))
                    # Update heartbeat on ping
                    manager.update_heartbeat(user.id)
                except:
                    # Connection is dead, break the loop
                    logger.warning(f"User {user.id} connection is dead, breaking loop")
                    break
                    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user.id if user else 'unknown'}")
        if user:
            manager.disconnect_user(user.id)
    except WebSocketException as e:
        logger.error(f"WebSocket exception: {e}")
        if user:
            manager.disconnect_user(user.id)
    except Exception as e:
        logger.error(f"Unexpected error in WebSocket: {e}")
        if user:
            manager.disconnect_user(user.id)
    finally:
        # Ensure cleanup happens
        if user:
            manager.disconnect_user(user.id)

async def verify_chat_access(user: User, chat_type: str, thread_id: int, workspace_id: int, session: Session) -> bool:
    """Verify user has access to the specified chat - same permissions as REST APIs"""
    try:
        cache_key = f"{chat_type}:{thread_id}:{workspace_id}"
        cached_access = cache_manager.get_access(cache_key)
        
        if cached_access is not None:
            return cached_access

        if chat_type == "group":
            # Same logic as REST API - no workspace access check for group chats
            # Group chats are accessible by all users in the workspace
            group = session.exec(select(ChatGroup).where(
                (ChatGroup.id == thread_id) & (ChatGroup.workspace_id == workspace_id)
            )).first()
            
            # Add debugging
            if not group:
                logger.warning(f"Group chat not found: thread_id={thread_id}, workspace_id={workspace_id}")
            else:
                logger.info(f"Group chat access granted: group_id={group.id}, workspace_id={group.workspace_id}")
            
            has_access = group is not None
            cache_manager.cache_access(cache_key, has_access)
            return has_access
        
        elif chat_type == "dm":
            # Same logic as REST API - only channel managers can access DM threads
            # Check if user is a channel manager in any channel in this workspace
            from src.workspaceChannels.models import WorkspaceChannel
            from src.projects.utils import check_user_is_channel_manager
            
            workspace_channels = session.exec(
                select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)
            ).all()
            
            is_manager = False
            for channel in workspace_channels:
                if check_user_is_channel_manager(user.id, channel.id, session):
                    is_manager = True
                    break
            
            if not is_manager:
                has_access = False
            else:
                # Check if user is a participant in the DM thread
                thread = session.exec(select(ChatDMThread).where(
                    (ChatDMThread.id == thread_id) & 
                    (ChatDMThread.workspace_id == workspace_id) &
                    ((ChatDMThread.user1_id == user.id) | (ChatDMThread.user2_id == user.id))
                )).first()
                has_access = thread is not None
            
            cache_manager.cache_access(cache_key, has_access)
            return has_access
        
        elif chat_type == "project":
            # Same logic as REST API - check channel access
            thread = session.exec(select(ChatProjectThread).where(ChatProjectThread.id == thread_id)).first()
            if not thread:
                has_access = False
            else:
                project = session.exec(select(Project).where(Project.id == thread.project_id)).first()
                if not project:
                    has_access = False
                else:
                    # Check if user has access to the project's channel
                    from src.chat.router import check_user_channel_access
                    has_access = check_user_channel_access(user.id, project.channel_id, session)
            
            cache_manager.cache_access(cache_key, has_access)
            return has_access
        
        elif chat_type == "task":
            # Same logic as REST API - check channel access or task assignee
            thread = session.exec(select(ChatTaskThread).where(ChatTaskThread.id == thread_id)).first()
            if not thread:
                has_access = False
            else:
                task = session.exec(select(ProjectTask).where(ProjectTask.id == thread.task_id)).first()
                if not task:
                    has_access = False
                else:
                    project = session.exec(select(Project).where(Project.id == task.project_id)).first()
                    if not project:
                        has_access = False
                    else:
                        # Check if user has access to the project's channel OR is the task assignee
                        from src.chat.router import check_user_channel_access
                        has_channel_access = check_user_channel_access(user.id, project.channel_id, session)
                        is_assignee = task.assignee_id == user.id
                        has_access = has_channel_access or is_assignee
            
            cache_manager.cache_access(cache_key, has_access)
            return has_access
        
        has_access = False
        cache_manager.cache_access(cache_key, has_access)
        return has_access
    except Exception as e:
        logger.error(f"Error verifying chat access: {e}")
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
        logger.error(f"Error saving message to database: {e}")
        session.rollback()
        return None 