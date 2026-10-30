from collections.abc import AsyncGenerator
from typing import Any

from fastapi import APIRouter
from fastapi.sse import EventSourceResponse, ServerSentEvent
from openai.types.chat import ChatCompletionUserMessageParam

from docextract.api.dependencies import AsyncOpenAIDep, SettingsDep
from docextract.api.schemas.chat import ChatRequest
from docextract.mapper.prompts import map_system_prompt
from docextract.service.chat import stream_chat

chat_router = APIRouter(prefix="/chat")

@chat_router.post("", response_class=EventSourceResponse)
async def chat(
    chat_request: ChatRequest,
    llm_client: AsyncOpenAIDep,
    settings: SettingsDep
    ) -> AsyncGenerator[ServerSentEvent, Any]:
    system_message = map_system_prompt("assistant_emploi", "v1")
    user_message = ChatCompletionUserMessageParam(role="user", content=chat_request.message)
    async for event in \
        stream_chat(user_message, chat_request.conversation_id, llm_client, settings.llm.model, system_message):
        yield event
