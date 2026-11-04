from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import Any

from fastapi import APIRouter
from fastapi.sse import EventSourceResponse, ServerSentEvent

from docextract.api.dependencies import LlmProviderDep, SettingsDep
from docextract.api.schemas.chat import ChatRequest
from docextract.enums.sse_event_enum import SseEventEnum
from docextract.llm.types import Message
from docextract.mapper.prompts import map_system_prompt
from docextract.service.chat import stream_chat

chat_router = APIRouter(prefix="/chat")


@chat_router.post("", response_class=EventSourceResponse)
async def chat(
    chat_request: ChatRequest, llm_provider: LlmProviderDep, settings: SettingsDep
) -> AsyncGenerator[ServerSentEvent, Any]:
    system_message = map_system_prompt("assistant_emploi", "v1")
    user_message = Message(role="user", content=chat_request.message)
    async with aclosing(
        stream_chat(
            user_message,
            chat_request.conversation_id,
            llm_provider,
            system_message,
            settings.llm.max_context_tokens,
            settings.llm.threshold_max_context_tokens,
        )
    ) as stream:
        async for data in stream:
            yield ServerSentEvent(event=SseEventEnum.CHAT, data=data)
