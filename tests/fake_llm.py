from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

from openai import Omit, omit
from openai.types.chat import (
    ChatCompletionFunctionToolParam,
    ChatCompletionMessageParam,
    ChatCompletionToolChoiceOptionParam,
)

from docextract.core import get_llm_provider
from docextract.core.llm_client import get_llm_resume_provider
from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.llm.types import ToolCall
from docextract.main import app
from tests.llm.fake_provider import FakeProvider


def make_chunck(
    text: str | None = None,
    index: int | None = None,
    id: str | None = None,
    name: str | None = None,
    arguments: str | None = None,
):
    tool_calls = make_tool_chunck(index, id, name, arguments) if index is not None else None
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text, tool_calls=tool_calls))])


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


def use_fake_llm_provider(fake_provider: FakeProvider, fake_resume_provider: FakeProvider) -> None:
    app.dependency_overrides[get_llm_provider] = lambda: fake_provider
    app.dependency_overrides[get_llm_resume_provider] = lambda: fake_resume_provider
