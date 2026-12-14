from collections.abc import AsyncGenerator, Sequence

from docextract.llm.provider import LlmProvider
from docextract.llm.types import LlmResponse, LlmStreamResponse, Message, ToolChoice, ToolDefinition


class SpyLlmProvider(LlmProvider):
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

    async def stream(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> AsyncGenerator[LlmStreamResponse, None]:
        async for token in self._inner.stream(messages, temperature=temperature, tools=tools, tool_choice=tool_choice):
            yield token

    async def aclose(self) -> None:
        await self._inner.aclose()
