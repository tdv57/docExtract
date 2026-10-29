from functools import lru_cache

from openai import AsyncOpenAI

from docextract.core.config import get_settings


@lru_cache
def get_llm_client() -> AsyncOpenAI:
    llm_settings = get_settings().llm
    return AsyncOpenAI(
        base_url=llm_settings.open_ai_base_url, api_key=llm_settings.openrouter_api_key.get_secret_value()
    )
