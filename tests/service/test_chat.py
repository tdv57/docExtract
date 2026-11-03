import asyncio
from collections.abc import Generator

import pytest
from tests.fake_llm import FakeProvider

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import Message
from docextract.models.chat_event import Error, TextDelta
from docextract.service.chat import stream_chat
from docextract.service.history import _HISTORY


@pytest.fixture(autouse=True)
def clean_history() -> Generator[None]:
    _HISTORY.clear()
    yield
    _HISTORY.clear()


async def test_stream_chat_error_mid_stream():
    provider = FakeProvider(["Bon", "jour"], error_after=1, error=DocExtractError(ErrorCode.LLM_ERROR, "boom"))
    message_1 = [
        t
        async for t in stream_chat(
            Message(role="user", content="Salut"), "c1", provider, Message(role="system", content="system")
        )
    ]
    message_2 = [
        t
        async for t in stream_chat(
            Message(role="user", content="ça va?"), "c1", provider, Message(role="system", content="system")
        )
    ]

    assert message_1 == [TextDelta(text="Bon"), Error(message="boom")]

    assert message_2 == [TextDelta(text="Bon"), Error(message="boom")]

    assert _HISTORY["c1"] == [Message(role="system", content="system")]

    assert provider.calls[0] == [Message(role="system", content="system"), Message(role="user", content="Salut")]
    assert provider.calls[1] == [Message(role="system", content="system"), Message(role="user", content="ça va?")]


async def test_interruption_closes_provider():
    provider = FakeProvider(["Bon", "jour"], gate=asyncio.Event())
    sse = stream_chat(Message(role="user", content="Salut"), "c1", provider, Message(role="system", content="system"))
    first_token = await anext(sse)
    assert first_token == TextDelta(text="Bon")
    assert not provider.closed
    await sse.aclose()
    assert provider.closed
    assert _HISTORY["c1"] == [Message(role="system", content="system")]
