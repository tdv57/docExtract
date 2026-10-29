from collections.abc import AsyncGenerator, Generator
from pathlib import Path
from typing import Any

import pytest
from openai import AsyncOpenAI

from docextract.core import get_llm_client
from docextract.core.config.settings import get_settings


@pytest.fixture(autouse=True)
def fake_env(tmp_path: Path) -> Generator[Any, Any, Any]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
async def llm_client() -> AsyncGenerator[AsyncOpenAI, None]:
    get_llm_client.cache_clear()
    llm_client = get_llm_client()
    yield llm_client
    await llm_client.close()
    get_llm_client.cache_clear()
