from types import SimpleNamespace
from typing import Any

from docextract.core.llm_client import get_llm_client
from docextract.main import app


def make_chunck(text: str | None):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                delta=SimpleNamespace(content=text) # permet de faire client.choices[0].delta.content = text moqué
            )
        ]
    )

class FakeLLM:

    def __init__(self, tokens: list[str], error: Exception | None = None):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.calls: list[list[Any]] = []
        self.error = error
        self.tokens = tokens

    async def _create(self, model, messages, stream = False, **_):
        # On simule .create et les args sont listés sous la forme d'un dico
        self.calls.append(list(messages))  # on met le dico dans calls pour assert plus tard

        if stream:
            return self._stream()

        if self.error:
            raise self.error
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="".join(self.tokens)))]
        )

    async def _stream(self) -> Any:
        yield(SimpleNamespace(choices=[]))
        for d in self.tokens:
            yield make_chunck(d)
        if self.error:
            raise self.error

def use_fake_llm(fake: FakeLLM) -> None:
    app.dependency_overrides[get_llm_client] = lambda: fake
