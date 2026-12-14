from functools import lru_cache

from openai import AsyncOpenAI

from docextract.core.config import Settings, get_settings
from docextract.enums.llm_agent_enum import LlmAgentEnum
from docextract.llm import LlmProvider, OpenAIProvider
from docextract.llm.recording_provider import RecordingContext, RecordingProvider
from docextract.observability.conversation_journal import ConversationJournalStore
from docextract.prompts.prompt_reference import ASSISTANT_EMPLOI_PROMPT, ASSISTANT_RESUME_PROMPT


@lru_cache
def get_llm_client() -> AsyncOpenAI:
    llm_settings = get_settings().llm
    return AsyncOpenAI(
        base_url=llm_settings.open_ai_base_url, api_key=llm_settings.openrouter_api_key.get_secret_value()
    )


@lru_cache
def get_llm_provider() -> LlmProvider:
    return OpenAIProvider(get_llm_client(), get_settings().llm.model)


@lru_cache
def get_llm_resume_provider() -> LlmProvider:
    return OpenAIProvider(get_llm_client(), get_settings().llm.resume_model)


def build_chat_llm_provider(
    llm_provider: LlmProvider,
    conversation_id: str,
    settings: Settings,
    journal_store: ConversationJournalStore,
) -> LlmProvider:
    if not settings.debug.enabled:
        return llm_provider
    context = RecordingContext(
        conversation_id=conversation_id,
        agent=LlmAgentEnum.ASSISTANT,
        system_prompt_name=ASSISTANT_EMPLOI_PROMPT.name,
        model=settings.llm.model,
    )
    return RecordingProvider(llm_provider, context, journal_store.get_or_create(conversation_id))


def build_chat_llm_resume_provider(
    llm_resume_provider: LlmProvider,
    conversation_id: str,
    settings: Settings,
    journal_store: ConversationJournalStore,
) -> LlmProvider:
    if not settings.debug.enabled:
        return llm_resume_provider
    context = RecordingContext(
        conversation_id=conversation_id,
        agent=LlmAgentEnum.RESUME,
        system_prompt_name=ASSISTANT_RESUME_PROMPT.name,
        model=settings.llm.resume_model,
    )
    return RecordingProvider(llm_resume_provider, context, journal_store.get_or_create(conversation_id))
