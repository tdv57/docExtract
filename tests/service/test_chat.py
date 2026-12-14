import asyncio
from collections.abc import Generator

import pytest
from tests.llm.fake_provider import FakeProvider
from tests.llm_helper import get_message_with_n_tokens
from tests.models.test_job_posting import minimal_job_posting

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import (
    TextMessage,
    TextStreamChunk,
    ToolCall,
    ToolCallDeclarationStream,
)
from docextract.models.chat_event import ContextEvent, Done, Error, TextDelta, ToolCallEvent, ToolResultEvent
from docextract.service.chat import stream_chat
from docextract.service.context import prepare_messages
from docextract.service.history import _HISTORY, History, get_history
from docextract.tools.extract_job_posting import EXTRACT_JOB_POSTING_TOOL_DEFINITION


@pytest.fixture
def system_message():
    return get_message_with_n_tokens(n_tokens=97, role="system")


@pytest.fixture
def user_message():
    return get_message_with_n_tokens(n_tokens=100, role="user")


@pytest.fixture(autouse=True)
def clean_history() -> Generator[None]:
    _HISTORY.clear()
    yield
    _HISTORY.clear()


async def test_stream_chat_error_mid_stream():
    provider = FakeProvider(["Bon", "jour"], error_after=1, error=DocExtractError(ErrorCode.LLM_ERROR, "boom"))
    resume_provider = FakeProvider(["Res", "umé"])
    message_1 = [
        t
        async for t in stream_chat(
            TextMessage(role="user", content="Salut"),
            "c1",
            provider,
            resume_provider,
            TextMessage(role="system", content="system"),
            [],
            1000,
            0.6,
            0.3,
            5,
        )
    ]
    message_2 = [
        t
        async for t in stream_chat(
            TextMessage(role="user", content="ça va?"),
            "c1",
            provider,
            resume_provider,
            TextMessage(role="system", content="system"),
            [],
            1000,
            0.6,
            0.3,
            5,
        )
    ]

    assert message_1 == [TextDelta(text="Bon"), Error(message="boom")]

    assert message_2 == [TextDelta(text="Bon"), Error(message="boom")]

    assert _HISTORY["c1"] == History(
        "c1", TextMessage(role="system", content="system"), [], 1000, 0.6, 0.3
    ).apply_round(
        TextMessage(role="user", content="Salut"), TextMessage(role="assistant", content="Bon"), 0, ""
    ).apply_round(TextMessage(role="user", content="ça va?"), TextMessage(role="assistant", content="Bon"), 0, "")

    assert provider.calls[0].messages == [
        TextMessage(role="system", content="system"),
        TextMessage(role="user", content="Salut"),
    ]
    assert provider.calls[1].messages == [
        TextMessage(role="system", content="system"),
        TextMessage(role="user", content="Salut"),
        TextMessage(role="assistant", content="Bon"),
        TextMessage(role="user", content="ça va?"),
    ]


async def test_interruption_closes_provider():
    provider = FakeProvider(["Bon", "jour"], gate=asyncio.Event())
    resume_provider = FakeProvider(["Res", "umé"])
    sse = stream_chat(
        TextMessage(role="user", content="Salut"),
        "c1",
        provider,
        resume_provider,
        TextMessage(role="system", content="system"),
        [],
        1000,
        0.6,
        0.3,
        5,
    )
    first_token = await anext(sse)
    assert first_token == TextDelta(text="Bon")
    assert not provider.closed
    await sse.aclose()
    assert provider.closed
    expected = History("c1", TextMessage(role="system", content="system"), [], 1000, 0.6, 0.3).apply_round(
        TextMessage(role="user", content="Salut"), TextMessage(role="assistant", content="Bon"), 0, ""
    )
    assert _HISTORY["c1"] == expected


async def test_message_too_large_trigger_single_error(system_message):
    provider = FakeProvider(["Bon", "jour"])
    resume_provider = FakeProvider(["Res", "umé"])
    history = get_history("c1", system_message, [], 1000, 0.6, 0.3)
    user_message = get_message_with_n_tokens(n_tokens=200, role="user", tag="user")
    before = prepare_messages(
        history.get_system_message(), history.get_resume(), user_message, history.get_recent_messages()
    )
    huge_message = get_message_with_n_tokens(n_tokens=1000, role="user", tag="huge")
    events = [
        event
        async for event in stream_chat(
            huge_message, "c1", provider, resume_provider, system_message, [], 1000, 0.6, 0.3, 5
        )
    ]

    assert len(events) == 1
    assert isinstance(events[0], Error)
    assert provider.calls == []
    assert (
        prepare_messages(
            history.get_system_message(), history.get_resume(), user_message, history.get_recent_messages()
        )
        == before
    )


async def test_truncation_emits_context_event_before_deltas(system_message, user_message):
    provider = FakeProvider(["Bon", "jour"])
    resume_provider = FakeProvider([""])
    history = get_history("c1", system_message, [], 1000, 1.0, 1.0)
    history.apply_round(
        get_message_with_n_tokens(n_tokens=200, role="user", tag="u1"),
        get_message_with_n_tokens(n_tokens=200, role="assistant", tag="a1"),
        0,
        "",
    )
    history.apply_round(
        get_message_with_n_tokens(n_tokens=200, role="user", tag="u2"),
        get_message_with_n_tokens(n_tokens=200, role="assistant", tag="a2"),
        0,
        "",
    )

    events: list[TextDelta | Done | Error | ContextEvent | ToolResultEvent | ToolCallEvent] = [
        event
        async for event in stream_chat(
            user_message, "c1", provider, resume_provider, system_message, [], 1000, 1.0, 1.0, 5
        )
    ]
    expected_types: list[type] = [ContextEvent, TextDelta, TextDelta, Done]
    assert [type(e) for e in events] == expected_types
    assert provider.calls[-1].messages == [
        system_message,
        get_message_with_n_tokens(n_tokens=200, role="user", tag="u2"),
        get_message_with_n_tokens(n_tokens=200, role="assistant", tag="a2"),
        user_message,
    ]


async def test_no_context_event_under_limit(system_message, user_message):
    provider = FakeProvider(tokens=[], mock_return_stream=[[TextStreamChunk(text="Bon"), TextStreamChunk(text="jour")]])
    resume_provider = FakeProvider(["Res", "umé"])

    events = [
        event
        async for event in stream_chat(
            user_message, "c1", provider, resume_provider, system_message, [], 1000, 0.6, 0.3, 5
        )
    ]

    assert [type(e) for e in events] == [TextDelta, TextDelta, Done]


async def test_unexpected_error_yield_error_log_and_return(caplog, user_message, system_message):
    provider = FakeProvider(["Bon", "jour"], error=RuntimeError("Boom"), error_after=1)
    resume_provider = FakeProvider(["Res", "umé"])

    events = [
        event
        async for event in stream_chat(
            user_message, "c1", provider, resume_provider, system_message, [], 1000, 0.6, 0.3, 5
        )
    ]

    assert events == [TextDelta(text="Bon"), Error(message="Erreur serveur")]


async def test_unexpected_doc_extract_error_yield_error_log_and_return(user_message, system_message):
    provider = FakeProvider(["Bon", "jour"], error=DocExtractError(ErrorCode.BAD_REQUEST, "Boom"), error_after=1)
    resume_provider = FakeProvider(["Res", "umé"])

    events = [
        event
        async for event in stream_chat(
            user_message, "c1", provider, resume_provider, system_message, [], 1000, 0.6, 0.3, 5
        )
    ]

    assert events == [TextDelta(text="Bon"), Error(message="Erreur serveur")]


async def test_stream_remember_messages(user_message, system_message):
    arguments_1 = minimal_job_posting().model_dump_json()
    arguments_2 = minimal_job_posting(experience_max_years=4).model_dump_json()
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=arguments_2,
    )
    provider = FakeProvider(
        tokens=[],
        mock_return_stream=[
            [
                TextStreamChunk(text="Salut"),
                ToolCallDeclarationStream(tool_call_id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
                tool_call_1,
            ],
            [
                TextStreamChunk(text="Salut2"),
                ToolCallDeclarationStream(tool_call_id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
                tool_call_2,
            ],
            [TextStreamChunk(text="fin")],
        ],
    )
    resume_provider = FakeProvider(["Res", "umé"])

    [
        event
        async for event in stream_chat(
            user_message, "c1", provider, resume_provider, system_message, [], 1000, 0.6, 0.3, 5
        )
    ]

    assert [message["role"] for message in provider.calls[1].messages] == [
        "system",
        "user",
        "assistant_tool_calls",
        "tool",
    ]
    assert [message["role"] for message in provider.calls[2].messages] == [
        "system",
        "user",
        "assistant_tool_calls",
        "tool",
        "assistant_tool_calls",
        "tool",
    ]
