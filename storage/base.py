from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from models import BaseConversationMessage


class ConversationStorageBase(ABC):
    """Abstract base class for conversation storage implementations"""
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """Test the connection to the storage backend"""
        pass
    
    @abstractmethod
    async def create_conversation(
        self, 
        conversation_id: str, 
        user_id: str,
        started_at: Optional[datetime] = None
    ) -> bool:
        """Create a new conversation"""
        pass
    
    @abstractmethod
    async def add_message(
        self, 
        conversation_id: str, 
        message: BaseConversationMessage
    ) -> bool:
        """Add a message to conversation"""
        pass
    
    @abstractmethod
    async def get_messages(
        self, 
        conversation_id: str, 
        limit: int = 100
    ) -> List[BaseConversationMessage]:
        """Get conversation messages in chronological order"""
        pass
    
    @abstractmethod
    async def get_conversation(
        self, 
        conversation_id: str
    ) -> Optional[dict]:
        """Get full conversation with metadata"""
        pass
    
    @abstractmethod
    async def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and all its messages"""
        pass
    
    @abstractmethod
    async def conversation_exists(self, conversation_id: str) -> bool:
        """Check if conversation exists"""
        pass
    
    @abstractmethod
    async def update_conversation_metadata(
        self, 
        conversation_id: str, 
        metadata: dict
    ) -> bool:
        """Update conversation metadata"""
        pass
    
    @abstractmethod
    async def get_user_conversations(
        self, 
        user_id: str, 
        limit: int = 50
    ) -> List[dict]:
        """Get conversations for a specific user"""
        pass
