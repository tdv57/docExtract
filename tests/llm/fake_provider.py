import asyncio
from collections.abc import AsyncGenerator, Sequence
from dataclasses import dataclass
from typing import Any, cast

from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.llm.provider import LlmProvider
from docextract.llm.types import (
    LlmResponse,
    LlmStreamResponse,
    LlmUsage,
    Message,
    TextMessage,
    TextStreamChunk,
    ToolCall,
    ToolChoice,
    ToolDefinition,
)


@dataclass(frozen=True)
class CompleteProviderCall:
    tool_definitions: list[ToolDefinition]
    messages: list[Any]
    tool_choice: ToolChoice | None


class FakeProvider(LlmProvider):
    def __init__(
        self,
        tokens: list[str],
        finish_reason: FinishReasonEnum = FinishReasonEnum.stop,
        mock_return_complete: list[LlmResponse] | None = None,
        mock_return_stream: list[list[LlmStreamResponse]] | None = None,
        tool_calls: list[ToolCall] | None = None,
        error: Exception | None = None,
        error_after: int | None = None,
        gate: asyncio.Event | None = None,
    ):
        self.tokens = tokens
        self.tool_calls = [] if tool_calls is None else tool_calls
        self.error = error
        self.calls: list[CompleteProviderCall] = []
        self.error_after = error_after
        self.gate = gate
        self.closed = False
        self.client_closed = False
        self.finish_reason = finish_reason
        self.mock_return_complete = mock_return_complete
        self.mock_return_stream = mock_return_stream

    async def stream(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> AsyncGenerator[LlmStreamResponse, None]:
        self.calls.append(
            CompleteProviderCall(
                messages=cast(list[TextMessage], list(messages)), tool_definitions=list(tools), tool_choice=tool_choice
            )
        )
        try:
            if self.mock_return_stream is not None:
                current_return_stream, self.mock_return_stream = self.mock_return_stream[0], self.mock_return_stream[1:]
                for i, return_stream in enumerate(current_return_stream):
                    if self.error and i == self.error_after:
                        raise self.error
                    yield return_stream
                    if i == 0 and self.gate:
                        await self.gate.wait()
                if self.error and self.error_after is None:
                    raise self.error
            for i, token in enumerate(self.tokens):
                if self.error and i == self.error_after:
                    raise self.error
                yield TextStreamChunk(text=token)
                if i == 0 and self.gate:
                    await self.gate.wait()
            if self.error and self.error_after is None:
                raise self.error
        finally:
            self.closed = True

    async def complete(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> LlmResponse:
        self.calls.append(
            CompleteProviderCall(
                messages=cast(list[Message], list(messages)), tool_choice=tool_choice, tool_definitions=list(tools)
            )
        )
        if self.error:
            raise self.error
        if self.mock_return_complete is not None:
            if len(self.mock_return_complete) == 0:
                raise ValueError("Il n'y a plus de valeur de retour dans le Fake provider pour complete")
            response, self.mock_return_complete = self.mock_return_complete[0], self.mock_return_complete[1:]
            return response
        return LlmResponse(
            text="".join(self.tokens),
            model="mymodel",
            finish_reason=self.finish_reason,
            usage=LlmUsage(
                prompt_tokens=2,
                completion_tokens=5,
                total_tokens=7,
                reasoning_tokens=None,
            ),
            tool_calls=self.tool_calls,
        )

    async def aclose(self) -> None:
        self.client_closed = True
