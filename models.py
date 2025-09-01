from typing import Any, Optional

from pydantic import BaseModel


class ConversationMessage(BaseModel):
    role: str
    content: str
    tool_calls: Optional[Any] = None


class ChatRequest(BaseModel):
    messages: list[ConversationMessage]
    conversation_id: Optional[str] = None