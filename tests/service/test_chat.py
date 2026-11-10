import asyncio
from collections.abc import Generator

import pytest
from tests.fake_llm import FakeProvider, get_message_with_n_tokens

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import Message
from docextract.models.chat_event import ContextEvent, Done, Error, TextDelta
from docextract.service.chat import stream_chat
from docextract.service.history import _HISTORY, History, get_history

SYSTEM_MESSAGE = get_message_with_n_tokens(n_tokens=27, role="system")
USER_MESSAGE = get_message_with_n_tokens(n_tokens=30, role="user")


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
            Message(role="user", content="Salut"), "c1", provider, Message(role="system", content="system"), 1000, 0.6
        )
    ]
    message_2 = [
        t
        async for t in stream_chat(
            Message(role="user", content="ça va?"), "c1", provider, Message(role="system", content="system"), 1000, 0.6
        )
    ]

    assert message_1 == [TextDelta(text="Bon"), Error(message="boom")]

    assert message_2 == [TextDelta(text="Bon"), Error(message="boom")]

    assert _HISTORY["c1"] == History("c1", Message(role="system", content="system"), 1000, 0.6).apply_round(
        Message(role="user", content="Salut"), Message(role="assistant", content="Bon"), 0
    ).apply_round(Message(role="user", content="ça va?"), Message(role="assistant", content="Bon"), 0)

    assert provider.calls[0] == [Message(role="system", content="system"), Message(role="user", content="Salut")]
    assert provider.calls[1] == [
        Message(role="system", content="system"),
        Message(role="user", content="Salut"),
        Message(role="assistant", content="Bon"),
        Message(role="user", content="ça va?"),
    ]


async def test_interruption_closes_provider():
    provider = FakeProvider(["Bon", "jour"], gate=asyncio.Event())
    sse = stream_chat(
        Message(role="user", content="Salut"), "c1", provider, Message(role="system", content="system"), 1000, 0.6
    )
    first_token = await anext(sse)
    assert first_token == TextDelta(text="Bon")
    assert not provider.closed
    await sse.aclose()
    assert provider.closed
    expected = History("c1", Message(role="system", content="system"), 1000, 0.6).apply_round(
        Message(role="user", content="Salut"), Message(role="assistant", content="Bon"), 0
    )
    assert _HISTORY["c1"] == expected


async def test_message_too_large_trigger_single_error():
    provider = FakeProvider(["Bon", "jour"])
    history = get_history("c1", SYSTEM_MESSAGE, 100, 0.6)
    user_message = get_message_with_n_tokens(n_tokens=20, role="user", tag="user")
    before = history.get_messages(user_message)
    huge_message = get_message_with_n_tokens(n_tokens=100, role="user", tag="huge")
    events = [event async for event in stream_chat(huge_message, "c1", provider, SYSTEM_MESSAGE, 100, 0.6)]

    assert len(events) == 1
    assert isinstance(events[0], Error)
    assert provider.calls == []
    assert history.get_messages(user_message) == before


async def test_truncation_emits_context_event_before_deltas():
    provider = FakeProvider(["Bon", "jour"])
    history = get_history("c1", SYSTEM_MESSAGE, 100, 1.0)
    history.apply_round(
        get_message_with_n_tokens(n_tokens=20, role="user", tag="u1"),
        get_message_with_n_tokens(n_tokens=20, role="assistant", tag="a1"),
        0,
    )
    history.apply_round(
        get_message_with_n_tokens(n_tokens=20, role="user", tag="u2"),
        get_message_with_n_tokens(n_tokens=20, role="assistant", tag="a2"),
        0,
    )

    events: list[TextDelta | Done | Error | ContextEvent] = [
        event async for event in stream_chat(USER_MESSAGE, "c1", provider, SYSTEM_MESSAGE, 100, 1.0)
    ]
    expected_types: list[type] = [ContextEvent, TextDelta, TextDelta, Done]
    assert [type(e) for e in events] == expected_types
    assert provider.calls[-1] == [
        SYSTEM_MESSAGE,
        get_message_with_n_tokens(n_tokens=20, role="user", tag="u2"),
        get_message_with_n_tokens(n_tokens=20, role="assistant", tag="a2"),
        USER_MESSAGE,
    ]


async def test_no_context_event_under_limit():
    provider = FakeProvider(["Bon", "jour"])

    events = [event async for event in stream_chat(USER_MESSAGE, "c1", provider, SYSTEM_MESSAGE, 1000, 0.6)]

    assert [type(e) for e in events] == [TextDelta, TextDelta, Done]
