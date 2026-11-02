from collections.abc import AsyncGenerator
from typing import Any

from fastapi import APIRouter
from fastapi.sse import EventSourceResponse, ServerSentEvent

from docextract.api.dependencies import LlmProviderDep
from docextract.api.schemas.chat import ChatRequest
from docextract.enums.sse_event_enum import SseEventEnum
from docextract.llm.types import Message
from docextract.mapper.prompts import map_system_prompt
from docextract.service.chat import stream_chat

chat_router = APIRouter(prefix="/chat")


@chat_router.post("", response_class=EventSourceResponse)
async def chat(chat_request: ChatRequest, llm_provider: LlmProviderDep) -> AsyncGenerator[ServerSentEvent, Any]:
    system_message = map_system_prompt("assistant_emploi", "v1")
    user_message = Message(role="user", content=chat_request.message)
    async for data in stream_chat(user_message, chat_request.conversation_id, llm_provider, system_message):
        yield ServerSentEvent(event=SseEventEnum.CHAT, data=data)
