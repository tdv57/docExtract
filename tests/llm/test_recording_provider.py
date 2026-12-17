import logging
from contextlib import aclosing
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import BaseModel
from tests.llm.fake_provider import FakeProvider

from docextract.enums.llm_agent_enum import LlmAgentEnum
from docextract.enums.llm_exchange_end_reason_enum import LlmExchangeEndReasonEnum
from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.recording_provider import RecordingContext, RecordingProvider
from docextract.llm.types import (
    AssistantToolCallMessage,
    LlmStreamResponse,
    Message,
    TextMessage,
    TextStreamChunk,
    ToolCall,
    ToolCallDeclarationStream,
    ToolDefinition,
    ToolMessage,
)
from docextract.models.debug_log import LlmExchangeLog
from docextract.models.llm_exchange import LlmExchange, LlmExchangeTool
from docextract.observability.conversation_journal import ConversationJournal

NOW = datetime(2026, 12, 14, 10, 30, tzinfo=UTC)
LOGGER_NAME = "docextract.llm.recording_provider"
USER_MESSAGE = TextMessage(role="user", content="Annonce secrète")
PING_CALL = ToolCall(id="1", name="ping", arguments='{"target": "a"}')


class PingArgs(BaseModel):
    target: str


PING_TOOL = ToolDefinition(name="ping", description="Ping", parameters=PingArgs)


@pytest.fixture
def journal() -> ConversationJournal:
    return ConversationJournal(timedelta(minutes=60), lambda: NOW)


@pytest.fixture
def logs_visible_by_caplog(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(logging.getLogger("docextract"), "propagate", True)


class BrokenJournal(ConversationJournal):
    def add(self, log: LlmExchangeLog) -> None:
        raise RuntimeError("Journal en panne")


@pytest.fixture
def broken_journal() -> BrokenJournal:
    return BrokenJournal(timedelta(minutes=60), lambda: NOW)


def make_provider(inner: FakeProvider, journal: ConversationJournal) -> RecordingProvider:
    context = RecordingContext(
        conversation_id="c1",
        agent=LlmAgentEnum.ASSISTANT,
        system_prompt_name="assistant_emploi/v2",
        model="mymodel",
    )
    return RecordingProvider(inner, context, journal, clock=lambda: NOW)


def assert_single_exchange_and_return_exchange(journal: ConversationJournal) -> LlmExchange:
    logs = journal.get_logs()
    assert len(logs) == 1
    return logs[0].value


async def test_stream_relays_chunks_and_records_one_exchange(journal):
    chunks: list[LlmStreamResponse] = [
        TextStreamChunk(text="Je "),
        TextStreamChunk(text="regarde"),
        ToolCallDeclarationStream(tool_call_id="1", name="ping"),
        PING_CALL,
    ]
    provider = make_provider(FakeProvider([], mock_return_stream=[chunks]), journal)

    received = [chunk async for chunk in provider.stream([USER_MESSAGE], tools=[PING_TOOL])]

    assert received == chunks
    exchange = assert_single_exchange_and_return_exchange(journal)
    assert exchange.end_reason == LlmExchangeEndReasonEnum.COMPLETED
    assert exchange.agent == LlmAgentEnum.ASSISTANT
    assert exchange.system_prompt_name == "assistant_emploi/v2"
    assert exchange.response.text == "Je regarde"
    assert exchange.response.tool_calls == [PING_CALL]
    assert journal.get_logs()[0].created_at == NOW


async def test_request_is_recorded_with_our_types_and_forwarded_unchanged(journal):
    messages: list[Message] = [
        USER_MESSAGE,
        AssistantToolCallMessage(role="assistant_tool_calls", tool_calls=[PING_CALL], content=""),
        ToolMessage(role="tool", tool_call_id="1", content="pong"),
    ]
    inner = FakeProvider(["ok"])

    await make_provider(inner, journal).complete(messages, temperature=0.5, tools=[PING_TOOL], tool_choice=PING_TOOL)

    request = assert_single_exchange_and_return_exchange(journal).request
    assert request.model == "mymodel"
    assert request.temperature == 0.5
    assert request.messages == messages
    assert request.tools == [LlmExchangeTool(name="ping", description="Ping", parameters=PingArgs.model_json_schema())]
    assert request.tool_choice == "ping"
    assert inner.calls[0].messages == messages
    assert inner.calls[0].tool_definitions == [PING_TOOL]
    assert inner.calls[0].tool_choice == PING_TOOL


async def test_log_with_tools_survives_a_json_round_trip(journal):
    messages: list[Message] = [
        USER_MESSAGE,
        AssistantToolCallMessage(role="assistant_tool_calls", tool_calls=[PING_CALL], content=""),
        ToolMessage(role="tool", tool_call_id="1", content="pong"),
    ]
    await make_provider(FakeProvider([], tool_calls=[PING_CALL]), journal).complete(messages, tools=[PING_TOOL])

    log = journal.get_logs()[0]
    assert LlmExchangeLog.model_validate_json(log.model_dump_json()) == log


async def test_recorded_request_is_not_affected_by_later_changes(journal):
    message = AssistantToolCallMessage(role="assistant_tool_calls", tool_calls=[PING_CALL], content="avant")
    messages: list[Message] = [message]

    await make_provider(FakeProvider(["ok"]), journal).complete(messages)
    message["content"] = "après"
    messages.append(USER_MESSAGE)

    assert assert_single_exchange_and_return_exchange(journal).request.messages == [
        AssistantToolCallMessage(role="assistant_tool_calls", tool_calls=[PING_CALL], content="avant")
    ]


async def test_complete_returns_the_inner_response_and_records_it(journal):
    response = await make_provider(FakeProvider(["Rés", "umé"]), journal).complete([USER_MESSAGE])

    assert response.text == "Résumé"
    exchange = assert_single_exchange_and_return_exchange(journal)
    assert exchange.end_reason == LlmExchangeEndReasonEnum.COMPLETED
    assert exchange.response.text == "Résumé"


async def test_stream_failure_is_recorded_and_raised_again(journal):
    error = DocExtractError(ErrorCode.LLM_ERROR, "Invalid key sk-secret")
    provider = make_provider(FakeProvider(["Bon", "jour"], error=error, error_after=1), journal)

    with pytest.raises(DocExtractError) as exc_info:
        _ = [chunk async for chunk in provider.stream([USER_MESSAGE])]

    assert exc_info.value is error
    exchange = assert_single_exchange_and_return_exchange(journal)
    assert exchange.end_reason == LlmExchangeEndReasonEnum.FAILED
    assert exchange.response.text == "Bon"
    assert "sk-secret" not in exchange.model_dump_json()


async def test_complete_failure_is_recorded_and_raised_again(journal):
    error = DocExtractError(ErrorCode.LLM_ERROR, "Boom")

    with pytest.raises(DocExtractError) as exc_info:
        await make_provider(FakeProvider([], error=error), journal).complete([USER_MESSAGE])

    assert exc_info.value is error
    assert assert_single_exchange_and_return_exchange(journal).end_reason == LlmExchangeEndReasonEnum.FAILED


async def test_stop_records_partial_response_and_closes_inner_stream(journal):
    inner = FakeProvider(["Bon", "jour"])

    async with aclosing(make_provider(inner, journal).stream([USER_MESSAGE])) as stream:
        await anext(stream)

    exchange = assert_single_exchange_and_return_exchange(journal)
    assert exchange.end_reason == LlmExchangeEndReasonEnum.INTERRUPTED
    assert exchange.response.text == "Bon"
    assert inner.closed


async def test_info_log_has_neither_input_nor_output(journal, caplog, logs_visible_by_caplog):
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    await make_provider(FakeProvider(["Réponse"]), journal).complete([USER_MESSAGE])

    assert "llm_exchange conversation=c1" in caplog.text
    assert "agent=assistant prompt=assistant_emploi/v2 end_reason=completed" in caplog.text
    assert "Annonce secrète" not in caplog.text
    assert "Réponse" not in caplog.text


async def test_debug_log_has_input_and_output(journal, caplog, logs_visible_by_caplog):
    caplog.set_level(logging.DEBUG, logger=LOGGER_NAME)

    await make_provider(FakeProvider(["Réponse"]), journal).complete([USER_MESSAGE])

    assert "Annonce secrète" in caplog.text
    assert "Réponse" in caplog.text


async def test_broken_journal_does_not_break_the_stream(broken_journal, caplog, logs_visible_by_caplog):
    provider = make_provider(FakeProvider(["Bon", "jour"]), broken_journal)

    received = [chunk async for chunk in provider.stream([USER_MESSAGE])]

    assert received == [TextStreamChunk(text="Bon"), TextStreamChunk(text="jour")]
    assert "LLM exchange not fully recorded conversation=c1" in caplog.text
    assert "Journal en panne" in caplog.text


async def test_broken_journal_does_not_hide_the_provider_error(broken_journal):
    error = DocExtractError(ErrorCode.LLM_ERROR, "Boom")

    with pytest.raises(DocExtractError) as exc_info:
        await make_provider(FakeProvider([], error=error), broken_journal).complete([USER_MESSAGE])

    assert exc_info.value is error


async def test_unrecordable_request_is_still_sent_to_the_provider(journal):
    invalid_messages: list[Any] = [{"role": "unknown"}]
    inner = FakeProvider(["ok"])

    response = await make_provider(inner, journal).complete(invalid_messages)

    assert response.text == "ok"
    assert inner.calls[0].messages == invalid_messages
    assert journal.get_logs() == []
