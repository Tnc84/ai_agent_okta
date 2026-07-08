from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    thread_id: str | None = None
    confirmed: bool = False
    arguments: dict[str, Any] = Field(default_factory=dict)


class ChatMessageResponse(BaseModel):
    request_id: str
    thread_id: str
    status: Literal["informational", "requires_confirmation", "blocked_by_policy"]
    response: str
    result: dict[str, Any] = Field(default_factory=dict)
    tool: str | None = None


class MessageItem(BaseModel):
    role: str
    content: str
    created_at: datetime


class ThreadResponse(BaseModel):
    thread_id: str
    messages: list[MessageItem]
