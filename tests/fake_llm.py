import asyncio
from collections.abc import AsyncGenerator, Sequence
from types import SimpleNamespace
from typing import Any, Literal, cast

from docextract.core.llm_client import get_llm_provider
from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.llm.types import LlmResponse, LlmUsage, Message
from docextract.main import app


def make_chunck(text: str | None):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                delta=SimpleNamespace(content=text)  # permet de faire client.choices[0].delta.content = text moqué
            )
        ]
    )


class FakeLLM:
    def __init__(self, tokens: list[str], error: Exception | None = None):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.calls: list[list[Any]] = []
        self.error = error
        self.tokens = tokens

    async def _create(self, model, messages, stream=False, **_):
        # On simule .create et les args sont listés sous la forme d'un dico
        self.calls.append(list(messages))  # on met le dico dans calls pour assert plus tard

        if stream:
            return self._stream()

        if self.error:
            raise self.error
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="".join(self.tokens)), finish_reason=FinishReasonEnum.stop
                )
            ],
            usage=SimpleNamespace(completion_tokens_details=None, prompt_tokens=2, completion_tokens=5, total_tokens=7),
            model="mymodel",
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
        error: Exception | None = None,
        error_after: int | None = None,
        gate: asyncio.Event | None = None,
    ):
        self.tokens = tokens
        self.error = error
        self.calls: list[list[Message]] = []
        self.error_after = error_after
        self.gate = gate
        self.closed = False
        self.client_closed = False

    async def stream(self, messages: Sequence[Message], temperature: float = 0) -> AsyncGenerator[str, None]:
        self.calls.append(cast(list[Message], messages))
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

    async def complete(self, messages: Sequence[Message], temperature: float = 0) -> LlmResponse:
        self.calls.append(cast(list[Message], messages))
        if self.error:
            raise self.error
        return LlmResponse(
            text="".join(self.tokens),
            model="mymodel",
            finish_reason=FinishReasonEnum.stop,
            usage=LlmUsage(
                prompt_tokens=2,
                completion_tokens=5,
                total_tokens=7,
                reasoning_tokens=None,
            ),
        )

    async def aclose(self) -> None:
        self.client_closed = True


def use_fake_llm_provider(fake_provider: FakeProvider) -> None:
    app.dependency_overrides[get_llm_provider] = lambda: fake_provider


def get_message_with_n_tokens(n_tokens: int, role: Literal["system", "user", "assistant"], tag: str = ""):
    return Message(role=role, content=tag + "a" * (4 * (n_tokens - 4) - len(tag)))
