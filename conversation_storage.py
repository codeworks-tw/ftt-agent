import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool

from config import config
from models import ConversationMessage


class RedisConversationStorage:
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

    async def create_conversation(self, conversation_id: str) -> bool:
        """Create a new conversation with initial system message"""
        try:
            system_message = ConversationMessage(role="system", content="Conversation started", tool_calls=None)
            await self.redis.rpush(self._get_messages_key(conversation_id), system_message.json())
            await self.redis.expire(self._get_messages_key(conversation_id), 86400 * 7)
            return True
        except Exception as e:
            print(f"Error creating conversation: {e}")
            return False

    async def add_message(self, conversation_id: str, message: ConversationMessage) -> bool:
        """Add a message to conversation"""
        try:
            await self.redis.rpush(self._get_messages_key(conversation_id), message.json())
            await self.redis.expire(self._get_messages_key(conversation_id), 86400 * 7)
            return True
        except Exception as e:
            print(f"Error adding message: {e}")
            return False

    async def get_messages(self, conversation_id: str, limit: int = 100) -> list[ConversationMessage]:
        """Get conversation messages in chronological order"""
        try:
            messages_data = await self.redis.lrange(self._get_messages_key(conversation_id), 0, limit - 1)
            messages = []
            for msg_data in messages_data:
                try:
                    msg = ConversationMessage.model_validate_json(msg_data)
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


def create_connection_pool() -> ConnectionPool:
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