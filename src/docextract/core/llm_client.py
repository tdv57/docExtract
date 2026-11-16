from functools import lru_cache

from openai import AsyncOpenAI

from docextract.core.config import get_settings
from docextract.llm import LlmProvider, OpenAIProvider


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
