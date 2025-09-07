import os
from datetime import datetime
from typing import List, Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from config import config
from models import BaseConversationMessage

from .base import ConversationStorageBase


class MongoDBConversationStorage(ConversationStorageBase):
    """MongoDB implementation of conversation storage"""

    def __init__(self, client: AsyncIOMotorClient, database_name: str = "ftt_agent"):
        """
        Initialize MongoDB conversation storage

        Args:
            client: AsyncIOMotorClient instance (with connection pool)
            database_name: Name of the database to use
        """
        self.client = client
        self.db: AsyncIOMotorDatabase = client[database_name]
        self.conversations = self.db.conversations

    async def test_connection(self) -> bool:
        """Test the connection to MongoDB"""
        try:
            await self.client.admin.command("ping")
            print("✅ Connected to MongoDB")

            return True
        except Exception as e:
            print(f"❌ Failed to connect to MongoDB: {e}")
            return False

    async def create_conversation(self, conversation_id: str, user_id: str, started_at: Optional[datetime] = None) -> bool:
        """Create a new conversation"""
        try:
            if started_at is None:
                started_at = datetime.now()

            # Create initial system message
            system_message = BaseConversationMessage(
                role="system",
                content="Conversation started",
                timestamp=started_at
            )

            conversation_doc = {
                "conversation_id": conversation_id,
                "user_id": user_id,
                "started_at": started_at,
                "messages": [system_message.model_dump()],
                "metadata": {"status": "active", "tags": []},
            }

            await self.conversations.insert_one(conversation_doc)
            return True

        except DuplicateKeyError:
            print(f"Conversation {conversation_id} already exists")
            return False
        except Exception as e:
            print(f"Error creating conversation: {e}")
            return False

    async def add_message(self, conversation_id: str, message: BaseConversationMessage) -> bool:
        """Add a message to conversation"""
        try:
            # Ensure message has timestamp
            if message.timestamp is None:
                message.timestamp = datetime.now()

            message_doc = message.model_dump()

            result = await self.conversations.update_one(
                {"conversation_id": conversation_id}, {"$push": {"messages": message_doc}, "$set": {"metadata.status": "active"}}
            )

            return result.modified_count > 0

        except Exception as e:
            print(f"Error adding message: {e}")
            return False

    async def get_messages(self, conversation_id: str, limit: int = 100) -> List[BaseConversationMessage]:
        """Get conversation messages in chronological order"""
        try:
            conversation = await self.conversations.find_one({"conversation_id": conversation_id}, {"messages": {"$slice": limit}})

            if not conversation:
                return []

            messages = []
            for msg_doc in conversation.get("messages", []):
                try:
                    message = BaseConversationMessage.model_validate(msg_doc)
                    messages.append(message)
                except Exception as e:
                    print(f"Error parsing message: {e}")

            return messages

        except Exception as e:
            print(f"Error getting messages: {e}")
            return []

    async def get_conversation(self, conversation_id: str) -> Optional[dict]:
        """Get full conversation with metadata"""
        try:
            conversation = await self.conversations.find_one({"conversation_id": conversation_id})

            if not conversation:
                return None

            # Convert ObjectId to string for JSON serialization
            conversation["_id"] = str(conversation["_id"])

            # Convert datetime objects to ISO strings
            if "started_at" in conversation:
                conversation["started_at"] = conversation["started_at"].isoformat()

            return conversation

        except Exception as e:
            print(f"Error getting conversation: {e}")
            return None

    async def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and all its messages"""
        try:
            result = await self.conversations.delete_one({"conversation_id": conversation_id})
            return result.deleted_count > 0

        except Exception as e:
            print(f"Error deleting conversation: {e}")
            return False

    async def conversation_exists(self, conversation_id: str) -> bool:
        """Check if conversation exists"""
        try:
            count = await self.conversations.count_documents({"conversation_id": conversation_id})
            return count > 0

        except Exception as e:
            print(f"Error checking conversation existence: {e}")
            return False

    async def update_conversation_metadata(self, conversation_id: str, metadata: dict) -> bool:
        """Update conversation metadata"""
        try:
            result = await self.conversations.update_one({"conversation_id": conversation_id}, {"$set": {"metadata": metadata}})
            return result.modified_count > 0

        except Exception as e:
            print(f"Error updating conversation metadata: {e}")
            return False

    async def get_user_conversations(self, user_id: str, limit: int = 50) -> List[dict]:
        """Get conversations for a specific user"""
        try:
            cursor = (
                self.conversations.find(
                    {"user_id": user_id}, {"conversation_id": 1, "user_id": 1, "started_at": 1, "metadata": 1, "_id": 0}
                )
                .sort("started_at", -1)
                .limit(limit)
            )

            conversations = []
            async for doc in cursor:
                # Convert datetime to ISO string
                if "started_at" in doc:
                    doc["started_at"] = doc["started_at"].isoformat()
                conversations.append(doc)

            return conversations

        except Exception as e:
            print(f"Error getting user conversations: {e}")
            return []


def create_mongodb_client() -> AsyncIOMotorClient:
    """Create MongoDB client with connection pool from environment variables"""
    mongo_uri = config.MONGO_URI
    
    # Connection pool configuration
    max_pool_size = int(os.getenv("MONGO_MAX_POOL_SIZE", "100"))
    min_pool_size = int(os.getenv("MONGO_MIN_POOL_SIZE", "10"))
    max_idle_time_ms = int(os.getenv("MONGO_MAX_IDLE_TIME_MS", "30000"))
    server_selection_timeout_ms = int(os.getenv("MONGO_SERVER_SELECTION_TIMEOUT_MS", "5000"))
    connect_timeout_ms = int(os.getenv("MONGO_CONNECT_TIMEOUT_MS", "10000"))
    socket_timeout_ms = int(os.getenv("MONGO_SOCKET_TIMEOUT_MS", "20000"))

    try:
        return AsyncIOMotorClient(
            mongo_uri,
            maxPoolSize=max_pool_size,
            minPoolSize=min_pool_size,
            maxIdleTimeMS=max_idle_time_ms,
            serverSelectionTimeoutMS=server_selection_timeout_ms,
            connectTimeoutMS=connect_timeout_ms,
            socketTimeoutMS=socket_timeout_ms,
            retryWrites=True,
            retryReads=True,
        )
    except Exception as e:
        print(f"Error creating MongoDB client: {e}")
        raise e


# Create dependency function for MongoDB storage
def get_mongodb_storage():
    """Get MongoDB storage instance"""
    from main import mongodb_client

    if not mongodb_client:
        raise RuntimeError("MongoDB client not initialized")
    return MongoDBConversationStorage(mongodb_client)
