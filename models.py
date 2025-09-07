from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class BaseConversationMessage(BaseModel):
    role: str
    content: str
    timestamp: Optional[datetime] = None


class ConversationMessage(BaseConversationMessage):
    tool_calls: Optional[Any] = None


class ChatRequest(BaseModel):
    messages: list[BaseConversationMessage | ConversationMessage]
    conversation_id: Optional[str] = None
