import asyncio
from itertools import count

import pytest
from eval_models.measured_turn import MeasuredAgent, Timer

from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import LlmResponse, LlmUsage, TextMessage, ToolCall
from docextract.tools.tool_registry import TOOL_REGISTRY
from tests.llm.fake_provider import FakeProvider
from tests.models.test_job_posting import minimal_job_posting

USAGE = LlmUsage(prompt_tokens=100, completion_tokens=20, reasoning_tokens=5, total_tokens=120)
CONVERSATION = [TextMessage(role="user", content="Texte")]


async def test_records_full_turn_times_and_tokens():
    tool_call = ToolCall("1", TOOL_REGISTRY[0].tool_definition.name, minimal_job_posting().model_dump_json())
    provider = FakeProvider(
        tokens=[],
        mock_return_complete=[_response(tool_calls=[tool_call]), _response(text="Voici la fiche")],
    )

    run = await MeasuredAgent("luna", provider, _one_second_per_reading()).run_agent(CONVERSATION, TOOL_REGISTRY, 5)

    assert [message["role"] for message in provider.calls[0].messages] == ["system", "user"]
    assert [message["role"] for message in run.messages] == ["assistant_tool_calls", "tool", "assistant"]
    assert run.messages[-1]["content"] == "Voici la fiche"
    assert run.error is None
    assert run.total_seconds == 5
    assert [call.duration_seconds for call in run.llm_calls] == [1, 1]
    assert [call.usage for call in run.llm_calls] == [USAGE, USAGE]


async def test_records_and_logs_failure(caplog: pytest.LogCaptureFixture):
    provider = FakeProvider(tokens=[], error=DocExtractError(ErrorCode.LLM_ERROR, "panne"))

    run = await MeasuredAgent("luna", provider, _one_second_per_reading()).run_agent(CONVERSATION, TOOL_REGISTRY, 5)

    assert run.messages == []
    assert run.error is not None
    assert [(record.levelname, "luna" in record.getMessage()) for record in caplog.records] == [("WARNING", True)]


async def test_simultaneous_turns_do_not_share_measures():
    agent = MeasuredAgent("luna", FakeProvider(tokens=["Bonjour"]))

    first, second = await asyncio.gather(
        agent.run_agent(CONVERSATION, TOOL_REGISTRY, 5),
        agent.run_agent(CONVERSATION, TOOL_REGISTRY, 5),
    )

    assert len(first.llm_calls) == 1
    assert len(second.llm_calls) == 1


def _one_second_per_reading() -> Timer:
    counter = count()
    return lambda: float(next(counter))


def _response(text: str = "", tool_calls: list[ToolCall] | None = None) -> LlmResponse:
    return LlmResponse(
        text=text, model="model", finish_reason=FinishReasonEnum.stop, usage=USAGE, tool_calls=tool_calls or []
    )
