from typing import Annotated, Any

from fastapi import Depends

from docextract.api.schemas.chat import ChatRequest
from docextract.core.config import Settings, get_settings
from docextract.core.conversation_journal_store import get_conversation_journal_store
from docextract.core.llm_client import (
    build_chat_llm_provider,
    build_chat_llm_resume_provider,
    get_llm_provider,
    get_llm_resume_provider,
)
from docextract.llm.provider import LlmProvider
from docextract.observability.conversation_journal import ConversationJournalStore
from docextract.tools.tool_registry import TOOL_REGISTRY
from docextract.tools.types import Tool


def get_tool_registry() -> list[Tool[Any]]:
    return TOOL_REGISTRY


SettingsDep = Annotated[Settings, Depends(get_settings)]
ToolRegistryDep = Annotated[list[Tool[Any]], Depends(get_tool_registry)]
ConversationJournalStoreDep = Annotated[ConversationJournalStore, Depends(get_conversation_journal_store)]


def get_chat_llm_provider(
    chat_request: ChatRequest,
    llm_provider: Annotated[LlmProvider, Depends(get_llm_provider)],
    settings: SettingsDep,
    journal_store: ConversationJournalStoreDep,
) -> LlmProvider:
    return build_chat_llm_provider(llm_provider, chat_request.conversation_id, settings, journal_store)


def get_chat_llm_resume_provider(
    chat_request: ChatRequest,
    llm_resume_provider: Annotated[LlmProvider, Depends(get_llm_resume_provider)],
    settings: SettingsDep,
    journal_store: ConversationJournalStoreDep,
) -> LlmProvider:
    return build_chat_llm_resume_provider(llm_resume_provider, chat_request.conversation_id, settings, journal_store)


LlmProviderDep = Annotated[LlmProvider, Depends(get_chat_llm_provider)]
LlmResumeProviderDep = Annotated[LlmProvider, Depends(get_chat_llm_resume_provider)]
