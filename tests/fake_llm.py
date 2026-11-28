import asyncio
from collections.abc import AsyncGenerator, Sequence
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, cast

from openai import Omit, omit
from openai.types.chat import (
    ChatCompletionFunctionToolParam,
    ChatCompletionMessageParam,
    ChatCompletionToolChoiceOptionParam,
)

from docextract.core import get_llm_provider
from docextract.core.llm_client import get_llm_resume_provider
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
from docextract.main import app


def make_chunck(
    text: str | None = None,
    index: int | None = None,
    id: str | None = None,
    name: str | None = None,
    arguments: str | None = None,
):
    tool_calls = make_tool_chunck(index, id, name, arguments) if index is not None else None
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                delta=SimpleNamespace(
                    content=text, tool_calls=tool_calls
                )  # permet de faire client.choices[0].delta.content = text moqué
            )
        ]
    )


def make_tool_chunck(index: int, id: str | None, name: str | None, arguments: str | None):
    return [
        SimpleNamespace(
            index=index,
            id=id,
            function=SimpleNamespace(
                name=name,
                arguments=arguments,
            ),
        )
    ]


@dataclass(frozen=True)
class CompleteOpenAIProviderCall:
    tool_definitions: list[ChatCompletionFunctionToolParam] | Omit
    messages: list[ChatCompletionMessageParam]
    tool_choice: ChatCompletionToolChoiceOptionParam | Omit


@dataclass(frozen=True)
class CompleteProviderCall:
    tool_definitions: list[ToolDefinition]
    messages: list[Any]
    tool_choice: ToolChoice | None


@dataclass(frozen=True)
class ToolCallChunk:
    index: int
    tool_call_id: str | None
    name: str | None
    arguments: str | None


class FakeLLM:
    def __init__(
        self,
        tokens: list[str],
        finish_reason: FinishReasonEnum = FinishReasonEnum.stop,
        tool_calls: list[ToolCall] | None = None,
        tool_calls_chunks: list[ToolCallChunk] | None = None,
        error: Exception | None = None,
    ):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.calls: list[CompleteOpenAIProviderCall] = []
        self.error = error
        self.tokens = tokens
        self.tool_calls = [] if tool_calls is None else tool_calls
        self.tool_call_chunks: list[ToolCallChunk] = [] if tool_calls_chunks is None else tool_calls_chunks
        self.finish_reason = finish_reason

    async def _create(self, model, messages, tools=omit, tool_choice=omit, stream=False, **_):
        # On simule .create et les args sont listés sous la forme d'un dico
        self.calls.append(
            CompleteOpenAIProviderCall(messages=list(messages), tool_definitions=tools, tool_choice=tool_choice)
        )

        if stream:
            return self._stream()

        if self.error:
            raise self.error
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason=self.finish_reason,
                    message=SimpleNamespace(
                        content="".join(self.tokens),
                        tool_calls=[
                            SimpleNamespace(
                                id=tool_call.id,
                                type="function",
                                function=SimpleNamespace(name=tool_call.name, arguments=tool_call.arguments),
                            )
                            for tool_call in self.tool_calls
                        ],
                    ),
                )
            ],
            usage=SimpleNamespace(completion_tokens_details=None, prompt_tokens=2, completion_tokens=5, total_tokens=7),
            model=model,
        )

    async def _stream(self) -> Any:
        yield (SimpleNamespace(choices=[]))
        for d in self.tokens:
            yield make_chunck(d)
        for tool in self.tool_call_chunks:
            yield make_chunck(index=tool.index, id=tool.tool_call_id, name=tool.name, arguments=tool.arguments)
        if self.error:
            raise self.error


class FakeProvider:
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
                    await self.gate.wait()  # simule une interruption de réseau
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


def use_fake_llm_provider(fake_provider: FakeProvider, fake_resume_provider: FakeProvider) -> None:
    app.dependency_overrides[get_llm_provider] = lambda: fake_provider
    app.dependency_overrides[get_llm_resume_provider] = lambda: fake_resume_provider


class SpyLlmProvider:
    def __init__(self, inner: LlmProvider) -> None:
        self._inner = inner
        self.responses: list[LlmResponse] = []
        self.calls: list[CompleteProviderCall] = []

    async def complete(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> LlmResponse:
        response = await self._inner.complete(messages, temperature=temperature, tools=tools, tool_choice=tool_choice)
        self.responses.append(response)
        self.calls.append(
            CompleteProviderCall(
                messages=cast(list[Message], list(messages)), tool_choice=tool_choice, tool_definitions=list(tools)
            )
        )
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
