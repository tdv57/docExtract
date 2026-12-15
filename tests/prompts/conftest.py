from collections.abc import AsyncGenerator, Generator
from pathlib import Path
from typing import Any

import pytest

from docextract.core.config.settings import get_settings
from docextract.core.llm_client import get_base_llm_provider, get_base_llm_resume_provider, get_llm_client
from docextract.llm.provider import LlmProvider


@pytest.fixture(autouse=True)
def fake_env(tmp_path: Path) -> Generator[Any, Any, Any]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
async def llm_provider() -> AsyncGenerator[LlmProvider, None]:
    get_llm_client.cache_clear()
    get_base_llm_provider.cache_clear()
    llm_provider = get_base_llm_provider()
    yield llm_provider
    await llm_provider.aclose()
    get_llm_client.cache_clear()
    get_base_llm_provider.cache_clear()


@pytest.fixture
async def llm_resume_provider() -> AsyncGenerator[LlmProvider, None]:
    get_llm_client.cache_clear()
    get_base_llm_resume_provider.cache_clear()
    llm_resume_provider = get_base_llm_resume_provider()
    yield llm_resume_provider
    await llm_resume_provider.aclose()
    get_llm_client.cache_clear()
    get_base_llm_resume_provider.cache_clear()
