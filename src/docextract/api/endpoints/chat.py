from collections.abc import AsyncGenerator
from contextlib import aclosing

from fastapi import APIRouter, HTTPException
from fastapi.sse import EventSourceResponse

from docextract.api.dependencies import (
    ConversationJournalStoreDep,
    LlmProviderDep,
    LlmResumeProviderDep,
    SettingsDep,
    ToolRegistryDep,
)
from docextract.api.schemas.chat import ChatRequest, ChatSse
from docextract.enums.sse_event_enum import SseEventEnum
from docextract.llm.types import TextMessage
from docextract.mapper.prompts import map_system_prompt
from docextract.models.debug_log import LlmExchangeLog
from docextract.prompts.prompt_reference import ASSISTANT_EMPLOI_PROMPT
from docextract.service.chat import stream_chat
from docextract.service.history import delete_history

chat_router = APIRouter(prefix="/chat")


@chat_router.post("", response_class=EventSourceResponse)
async def chat(
    chat_request: ChatRequest,
    llm_provider: LlmProviderDep,
    llm_resume_provider: LlmResumeProviderDep,
    settings: SettingsDep,
    tools: ToolRegistryDep,
) -> AsyncGenerator[ChatSse]:
    system_message = map_system_prompt(ASSISTANT_EMPLOI_PROMPT.path, ASSISTANT_EMPLOI_PROMPT.version)
    user_message = TextMessage(role="user", content=chat_request.message)
    async with aclosing(
        stream_chat(
            user_message,
            chat_request.conversation_id,
            llm_provider,
            llm_resume_provider,
            system_message,
            tools,
            settings.llm.max_context_tokens,
            settings.llm.recent_messages_target_ratio,
            settings.llm.summary_target_ratio,
            settings.llm.max_agent_iterations,
        )
    ) as stream:
        async for data in stream:
            yield ChatSse(event=SseEventEnum.CHAT, data=data)


@chat_router.get(
    "/{conversation_id}/debug",
    responses={404: {"description": "Le mode debug est désactivé"}},
)
async def get_chat_debug(
    conversation_id: str,
    settings: SettingsDep,
    journal_store: ConversationJournalStoreDep,
) -> list[LlmExchangeLog]:
    if not settings.debug.enabled:
        raise HTTPException(status_code=404, detail="Le mode debug est désactivé")
    return journal_store.get_logs(conversation_id)


@chat_router.delete("/{conversation_id}", status_code=204)
async def delete_chat(
    conversation_id: str,
    journal_store: ConversationJournalStoreDep,
) -> None:
    delete_history(conversation_id)
    journal_store.delete(conversation_id)
