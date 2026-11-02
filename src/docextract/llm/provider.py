from collections.abc import AsyncIterator, Sequence
from typing import Protocol

from docextract.llm.types import LlmResponse, Message


class LlmProvider(Protocol):
    def stream(self, messages: Sequence[Message], temperature: float = 0) -> AsyncIterator[str]: ...

    async def complete(self, messages: Sequence[Message], temperature: float = 0) -> LlmResponse: ...

    async def aclose(self) -> None: ...
