from collections.abc import AsyncGenerator, Sequence
from typing import Protocol

from docextract.llm.types import LlmResponse, LlmStreamResponse, Message, ToolChoice, ToolDefinition


class LlmProvider(Protocol):
    def stream(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> AsyncGenerator[LlmStreamResponse, None]: ...

    async def complete(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> LlmResponse: ...

    async def aclose(self) -> None: ...
