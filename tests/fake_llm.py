import asyncio
from collections.abc import AsyncGenerator, Sequence
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Literal, cast

from openai import Omit, omit
from openai.types.chat import ChatCompletion, ChatCompletionFunctionToolParam, ChatCompletionMessageParam, ChatCompletionToolChoiceOptionParam

from docextract.core import get_llm_provider, get_tokenizer
from docextract.core.llm_client import get_llm_resume_provider
from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.llm.types import LlmResponse, LlmUsage, Message, ToolCall, ToolChoice, ToolDefinition
from docextract.main import app
from docextract.service.context import PER_MESSAGE_OVERHEAD


def make_chunck(text: str | None):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                delta=SimpleNamespace(content=text)  # permet de faire client.choices[0].delta.content = text moqué
            )
        ]
    )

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
    
class FakeLLM:
    def __init__(
        self, 
        tokens: list[str], 
        finish_reason: FinishReasonEnum = FinishReasonEnum.stop,
        tool_calls: list[ToolCall] | None = None, 
        error: Exception | None = None):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.calls: list[CompleteOpenAIProviderCall] = []
        self.error = error
        self.tokens = tokens
        self.tool_calls = [] if tool_calls is None else tool_calls
        self.finish_reason = finish_reason

    async def _create(self, model, messages, tools = omit, tool_choice = omit, stream=False, **_):
        # On simule .create et les args sont listés sous la forme d'un dico
        self.calls.append(CompleteOpenAIProviderCall(
            messages=list(messages),
            tool_definitions=tools,
            tool_choice=tool_choice
        )) 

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
                                function = SimpleNamespace(
                                    name=tool_call.name,
                                    arguments=tool_call.arguments
                                )
                            ) for tool_call in self.tool_calls
                        ]
                    )
                )
            ],
            usage=SimpleNamespace(completion_tokens_details=None, prompt_tokens=2, completion_tokens=5, total_tokens=7),
            model=model,
        )

    async def _stream(self) -> Any:
        yield (SimpleNamespace(choices=[]))
        for d in self.tokens:
            yield make_chunck(d)
        if self.error:
            raise self.error

class FakeProvider:
    def __init__(
        self,
        tokens: list[str],
        finish_reason: FinishReasonEnum = FinishReasonEnum.stop,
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

    async def stream(self, messages: Sequence[Message], temperature: float = 0) -> AsyncGenerator[str, None]:
        self.calls.append(CompleteProviderCall(
            messages=cast(list[Message], messages),
            tool_definitions=[],
            tool_choice=None
        ))
        try:
            for i, token in enumerate(self.tokens):
                if self.error and i == self.error_after:
                    raise self.error
                yield token
                if i == 0 and self.gate:
                    await self.gate.wait()  # simule une interruption de réseau
            if self.error and self.error_after is None:
                raise self.error
        finally:
            self.closed = True

    async def complete(
        self, messages: Sequence[Message], 
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (), 
        tool_choice: ToolChoice = "auto"
        ) -> LlmResponse:
        self.calls.append(CompleteProviderCall(
            messages=cast(list[Message], messages),
            tool_choice=tool_choice,
            tool_definitions=list(tools)
        ))
        if self.error:
            raise self.error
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
            tool_calls=self.tool_calls
        )

    async def aclose(self) -> None:
        self.client_closed = True


def use_fake_llm_provider(fake_provider: FakeProvider, fake_resume_provider: FakeProvider) -> None:
    app.dependency_overrides[get_llm_provider] = lambda: fake_provider
    app.dependency_overrides[get_llm_resume_provider] = lambda: fake_resume_provider


def get_message_with_n_tokens(n_tokens: int, role: Literal["system", "user", "assistant"], tag: str = ""):
    tokenizer = get_tokenizer()
    token_id = tokenizer.encode_single_token(" a")
    tag_encoded = tokenizer.encode(tag, disallowed_special=())
    if len(tag_encoded) > n_tokens - PER_MESSAGE_OVERHEAD:
        raise ValueError("Le nombre de tokens produit par le tag est plus grand que le nombre de tokens demandé")
    tag_encoded_len = len(tag_encoded)
    text_tokenized = tag_encoded + ([token_id] * (n_tokens - tag_encoded_len - PER_MESSAGE_OVERHEAD))
    text = tokenizer.decode(text_tokenized)
    assert len(tokenizer.encode(text, disallowed_special=())) == n_tokens - PER_MESSAGE_OVERHEAD, (
        f"le texte ne se re-tokenise pas en {n_tokens} tokens mais en {len(tokenizer.encode(text))}"
    )
    return Message(role=role, content=text)

def make_chat_completion(*, finish_reason: str, tool_calls: list[dict[Any, Any]] | None) -> ChatCompletion:
    return ChatCompletion.model_validate({
        "id": "chatcmpl-1",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [{
            "index": 0,
            "finish_reason": finish_reason,
            "message": {"role": "assistant", "content": None, "tool_calls": tool_calls},
        }],
    })