from typing import Literal

from fastapi.sse import ServerSentEvent
from pydantic import BaseModel, Field

from docextract.enums.sse_event_enum import SseEventEnum
from docextract.models.chat_event import ChatEventData


class ChatRequest(BaseModel):
    conversation_id: str
    message: str = Field(min_length=1, description="Message de l'utilisateur")


class ChatSse(ServerSentEvent):
    event: Literal[SseEventEnum.CHAT] = SseEventEnum.CHAT
    data: ChatEventData
