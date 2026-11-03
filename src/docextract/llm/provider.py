from collections.abc import AsyncGenerator, Sequence
from typing import Protocol

from docextract.llm.types import LlmResponse, Message


class LlmProvider(Protocol):
    def stream(self, messages: Sequence[Message], temperature: float = 0) -> AsyncGenerator[str, None]: ...

    async def complete(self, messages: Sequence[Message], temperature: float = 0) -> LlmResponse: ...

    async def aclose(self) -> None: ...
