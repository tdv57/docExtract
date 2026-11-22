from collections.abc import AsyncGenerator, Generator, Sequence
from pathlib import Path
from typing import Any

import pytest

from docextract.core import get_llm_provider
from docextract.core.config.settings import get_settings
from docextract.core.llm_client import get_llm_client, get_llm_resume_provider
from docextract.llm.provider import LlmProvider
from docextract.llm.types import LlmResponse, Message, TextMessage, ToolChoice, ToolDefinition


@pytest.fixture(autouse=True)
def fake_env(tmp_path: Path) -> Generator[Any, Any, Any]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
async def llm_provider() -> AsyncGenerator[LlmProvider, None]:
    get_llm_client.cache_clear()
    get_llm_provider.cache_clear()
    llm_provider = get_llm_provider()
    yield llm_provider
    await llm_provider.aclose()
    get_llm_client.cache_clear()
    get_llm_provider.cache_clear()


@pytest.fixture
async def llm_resume_provider() -> AsyncGenerator[LlmProvider, None]:
    get_llm_client.cache_clear()
    get_llm_resume_provider.cache_clear()
    llm_resume_provider = get_llm_resume_provider()
    yield llm_resume_provider
    await llm_resume_provider.aclose()
    get_llm_client.cache_clear()
    get_llm_resume_provider.cache_clear()


class SpyLlmProvider:
    def __init__(self, inner: LlmProvider) -> None:
        self._inner = inner
        self.responses: list[LlmResponse] = []

    async def complete(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> LlmResponse:
        response = await self._inner.complete(messages, temperature=temperature, tools=tools, tool_choice=tool_choice)
        self.responses.append(response)
        return response

    async def stream(self, messages: Sequence[TextMessage], temperature: float = 0) -> AsyncGenerator[str, None]:
        async for token in self._inner.stream(messages, temperature=temperature):
            yield token

    async def aclose(self) -> None:
        await self._inner.aclose()
