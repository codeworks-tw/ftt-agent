from datetime import datetime

import redis.asyncio as redis

from models import ConversationMessage


class RedisConversationStorage:
    def __init__(self, redis_url: str = "redis://:Hg@redis@localhost:6379"):
        self.redis = redis.from_url(redis_url)

    def _get_messages_key(self, conversation_id: str) -> str:
        return f"conv:{conversation_id}:messages"

    async def test_connection(self) -> bool:
        return await self.redis.ping()

    async def create_conversation(self, conversation_id: str) -> bool:
        """Create a new conversation with initial system message"""
        try:
            # Create initial system message
            system_message = ConversationMessage(
                role="system", content=f"Conversation started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", tool_calls=None
            )

            # Store initial message
            await self.redis.rpush(self._get_messages_key(conversation_id), system_message.json())

            # Set TTL for the conversation
            await self.redis.expire(self._get_messages_key(conversation_id), 86400 * 1)  # 7 days

            return True
        except Exception as e:
            print(f"Error creating conversation: {e}")
            return False

    async def add_message(self, conversation_id: str, message: ConversationMessage) -> bool:
        """Add a message to conversation"""
        try:
            # Add message to list
            message_data = message.model_dump_json()
            await self.redis.rpush(self._get_messages_key(conversation_id), message_data)

            # Refresh TTL
            await self.redis.expire(self._get_messages_key(conversation_id), 86400 * 1)

            return True
        except Exception as e:
            print(f"Error adding message: {e}")
            return False

    async def get_messages(self, conversation_id: str, limit: int = 100) -> list[ConversationMessage]:
        """Get conversation messages (most recent first)"""
        try:
            messages_data = await self.redis.lrange(self._get_messages_key(conversation_id), 0, limit - 1)

            messages = []
            for msg_data in messages_data:
                try:
                    msg = ConversationMessage.model_validate_json(msg_data)
                    messages.append(msg)
                except Exception as e:
                    print(f"Error parsing message: {e}")
                    continue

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


redis_conversation_storage = RedisConversationStorage()
