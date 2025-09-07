from datetime import datetime
from typing import List, Optional

import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool

from config import config
from models import BaseConversationMessage

from .base import ConversationStorageBase


class RedisConversationStorage(ConversationStorageBase):
    def __init__(self, pool: ConnectionPool):
        """
        Use an existing Redis connection pool.
        """
        self.redis = redis.Redis(connection_pool=pool)

    def _get_messages_key(self, conversation_id: str) -> str:
        return f"conv:{conversation_id}:messages"

    async def test_connection(self) -> bool:
        try:
            return await self.redis.ping()
        except Exception as e:
            print(f"Redis connection test failed: {e}")
            return False

    async def create_conversation(
        self, 
        conversation_id: str, 
        user_id: str,
        started_at: Optional[datetime] = None
    ) -> bool:
        """Create a new conversation with initial system message"""
        try:
            if started_at is None:
                started_at = datetime.now()
            
            system_message = BaseConversationMessage(role="system", content="Conversation started")
            await self.redis.rpush(self._get_messages_key(conversation_id), system_message.model_dump_json())
            await self.redis.expire(self._get_messages_key(conversation_id), 86400 * 7)
            
            # Store conversation metadata
            metadata_key = f"conv:{conversation_id}:metadata"
            metadata = {
                "conversation_id": conversation_id,
                "user_id": user_id,
                "started_at": started_at.isoformat(),
                "created_at": datetime.now().isoformat()
            }
            await self.redis.hset(metadata_key, mapping=metadata)
            await self.redis.expire(metadata_key, 86400 * 7)
            
            return True
        except Exception as e:
            print(f"Error creating conversation: {e}")
            return False

    async def add_message(self, conversation_id: str, message: BaseConversationMessage) -> bool:
        """Add a message to conversation"""
        try:
            await self.redis.rpush(self._get_messages_key(conversation_id), message.json())
            await self.redis.expire(self._get_messages_key(conversation_id), 86400 * 7)
            return True
        except Exception as e:
            print(f"Error adding message: {e}")
            return False

    async def get_messages(self, conversation_id: str, limit: int = 100) -> list[BaseConversationMessage]:
        """Get conversation messages in chronological order"""
        try:
            messages_data = await self.redis.lrange(self._get_messages_key(conversation_id), 0, limit - 1)
            messages = []
            for msg_data in messages_data:
                try:
                    msg = BaseConversationMessage.model_validate_json(msg_data)
                    messages.append(msg)
                except Exception as e:
                    print(f"Error parsing message: {e}")
            return messages
        except Exception as e:
            print(f"Error getting messages: {e}")
            return []

    async def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and all its messages"""
        try:
            await self.redis.delete(self._get_messages_key(conversation_id))
            return True
        except Exception as e:
            print(f"Error deleting conversation: {e}")
            return False

    async def conversation_exists(self, conversation_id: str) -> bool:
        """Check if conversation exists"""
        try:
            return await self.redis.exists(self._get_messages_key(conversation_id)) > 0
        except Exception as e:
            print(f"Error checking conversation existence: {e}")
            return False

    async def get_conversation(self, conversation_id: str) -> Optional[dict]:
        """Get full conversation with metadata"""
        try:
            metadata_key = f"conv:{conversation_id}:metadata"
            metadata = await self.redis.hgetall(metadata_key)
            
            if not metadata:
                return None
            
            messages = await self.get_messages(conversation_id)
            
            return {
                "conversation_id": metadata.get("conversation_id"),
                "user_id": metadata.get("user_id"),
                "started_at": metadata.get("started_at"),
                "created_at": metadata.get("created_at"),
                "messages": [msg.model_dump() for msg in messages]
            }
        except Exception as e:
            print(f"Error getting conversation: {e}")
            return None

    async def update_conversation_metadata(self, conversation_id: str, metadata: dict) -> bool:
        """Update conversation metadata"""
        try:
            metadata_key = f"conv:{conversation_id}:metadata"
            await self.redis.hset(metadata_key, mapping=metadata)
            await self.redis.expire(metadata_key, 86400 * 7)
            return True
        except Exception as e:
            print(f"Error updating conversation metadata: {e}")
            return False

    async def get_user_conversations(self, user_id: str, limit: int = 50) -> List[dict]:
        """Get conversations for a specific user"""
        try:
            # This is a simplified implementation for Redis
            # In a real scenario, you might want to maintain a separate index
            pattern = f"conv:*:metadata"
            keys = await self.redis.keys(pattern)
            
            conversations = []
            for key in keys[:limit]:
                metadata = await self.redis.hgetall(key)
                if metadata.get("user_id") == user_id:
                    conversations.append({
                        "conversation_id": metadata.get("conversation_id"),
                        "user_id": metadata.get("user_id"),
                        "started_at": metadata.get("started_at"),
                        "created_at": metadata.get("created_at")
                    })
            
            return conversations
        except Exception as e:
            print(f"Error getting user conversations: {e}")
            return []


def create_redis_connection_pool() -> ConnectionPool:
    return ConnectionPool.from_url(
        config.REDIS_URL,
        max_connections=20,
        retry_on_timeout=True,
        decode_responses=True,
        health_check_interval=30,
    )


# Create dependency function for conversation storage
def get_redis_storage():
    from main import redis_connection_pool

    if not redis_connection_pool:
        raise RuntimeError("Redis connection pool not initialized")
    return RedisConversationStorage(redis_connection_pool)
