import asyncio
import json
from typing import get_args
from unittest.mock import ANY

import pytest
from tests.llm.fake_provider import FakeProvider
from tests.llm_helper import get_llm_response_with_tool_calls
from tests.models.test_job_posting import minimal_job_posting

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import (
    AssistantToolCallMessage,
    LlmResponse,
    LlmStreamResponse,
    Message,
    TextMessage,
    TextStreamChunk,
    ToolCall,
    ToolCallDeclarationStream,
    ToolMessage,
)
from docextract.models.agent import JobPostingReply, TextReply, ToolErrorReply, ToolSuccessReply
from docextract.models.chat_event import (
    TextDelta,
    ToolCallEvent,
    ToolIdentifier,
    ToolResultErrorEvent,
    ToolResultSuccessEvent,
)
from docextract.service.agent import _run_tool_call, run_agent_turn, stream_agent_turn
from docextract.tools.extract_job_posting import EXTRACT_JOB_POSTING_TOOL_DEFINITION, extract_job_posting
from docextract.tools.tool_registry import TOOL_REGISTRY

TOOL_REGISTRY_DICT = {tool.tool_definition.name: tool for tool in TOOL_REGISTRY}


async def test_run_agent_turn_sends_tool_to_provider():
    llm_provider = FakeProvider(tokens=["Bon", "jour"])
    await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 2)
    call = llm_provider.calls[0]
    assert call.tool_definitions == [EXTRACT_JOB_POSTING_TOOL_DEFINITION]
    assert call.tool_choice == "auto"


async def test_run_agent_turn_return_only_text():
    llm_provider = FakeProvider(tokens=["Bon", "jour"])
    res = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 2))[0]
    assert res == [TextReply(reply="Bonjour")]


async def test_run_agent_turn_return_tool_call():
    tool_call = ToolCall(
        "1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=minimal_job_posting().model_dump_json()
    )
    llm_provider = FakeProvider(tokens=["Bonjour"], tool_calls=[tool_call])
    res = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 2))[0]
    assert res == [JobPostingReply(content=minimal_job_posting()), TextReply(reply="Bonjour")]


async def test_run_agent_turn_return_2_tool_calls():
    tool_call_1 = ToolCall(
        id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=minimal_job_posting().model_dump_json()
    )
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=minimal_job_posting(experience_max_years=4).model_dump_json(),
    )

    llm_provider = FakeProvider(tokens=["Bonjour"], tool_calls=[tool_call_1, tool_call_2])
    res = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 2))[0]
    assert res == [
        JobPostingReply(content=minimal_job_posting()),
        JobPostingReply(content=minimal_job_posting(experience_max_years=4)),
        TextReply(reply="Bonjour"),
    ]


async def test_run_tool_call_unknown_function_return_error_reply():
    tool_call = ToolCall(
        id="2", name="unknown", arguments=minimal_job_posting(experience_max_years=4).model_dump_json()
    )

    result = _run_tool_call(tool_call, TOOL_REGISTRY_DICT)

    assert isinstance(result[0], ToolErrorReply)
    assert result[0].tool_call_name == "unknown"


def test_run_tool_call_bad_args_return_error_reply():
    arguments = minimal_job_posting().model_dump(mode="json")
    arguments["experience_max_years"] = 4
    arguments["experience_min_years"] = 8
    tool_call = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments))

    result = _run_tool_call(tool_call, TOOL_REGISTRY_DICT)

    assert isinstance(result[0], ToolErrorReply)


async def test_correct_tool_call():
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_2 = minimal_job_posting().model_dump(mode="json")
    arguments_1["experience_max_years"] = 4
    arguments_1["experience_min_years"] = 8
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    tool_call_2 = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_2))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_response_3 = LlmResponse(text="Bonjour", model="", usage=None, finish_reason=None)
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2, llm_response_3])

    result = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 3))[0]

    assert len(result) == 2
    assert len(llm_provider.calls) == 3
    assert llm_provider.calls[1].messages[-2]["role"] == "assistant_tool_calls"
    assert llm_provider.calls[1].messages[-1]["role"] == "tool"
    assert isinstance(result[0], JobPostingReply)
    assert isinstance(result[1], TextReply)


async def test_correct_tool_call_message():
    arguments = minimal_job_posting().model_dump(mode="json")
    tool_call = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call])
    llm_response_2 = LlmResponse(text="Bonjour", model="", usage=None, finish_reason=None)
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2])

    result = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 3))[0]

    assert len(result) == 2
    assert len(llm_provider.calls) == 2
    assert llm_provider.calls[1].messages[-2]["role"] == "assistant_tool_calls"
    assert llm_provider.calls[1].messages[-1]["role"] == "tool"
    assert extract_job_posting(tool_call.arguments).model_dump_json() in llm_provider.calls[1].messages[-1]["content"]
    assert isinstance(result[0], JobPostingReply)
    assert isinstance(result[1], TextReply)


async def test_2_correct_tool_call_message():
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_2 = minimal_job_posting(experience_min_years=4).model_dump(mode="json")
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    tool_call_2 = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_2))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_response_3 = LlmResponse(text="Bonjour", model="", usage=None, finish_reason=None)
    llm_provider = FakeProvider(
        tokens=["Sa", "lut"], mock_return_complete=[llm_response_1, llm_response_2, llm_response_3]
    )

    result = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5))[0]

    assert len(result) == 3
    assert len(llm_provider.calls) == 3
    assert isinstance(result[0], JobPostingReply)
    assert isinstance(result[1], JobPostingReply)
    assert isinstance(result[2], TextReply)


async def test_failed_tool_call():
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_1["experience_max_years"] = 4
    arguments_1["experience_min_years"] = 8
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    tool_call_2 = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_response_3 = LlmResponse(text="Bonjour", model="", usage=None, finish_reason=None)
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2, llm_response_3])

    result = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 3))[0]

    assert len(result) == 1
    assert len(llm_provider.calls) == 3
    assert llm_provider.calls[1].messages[-2]["role"] == "assistant_tool_calls"
    assert llm_provider.calls[1].messages[-1]["role"] == "tool"
    assert isinstance(result[0], TextReply)


async def test_return_text_if_no_tool():
    llm_provider = FakeProvider(tokens=["Bon", "jour"])

    result = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5))[0]

    assert len(result) == 1
    assert len(llm_provider.calls) == 1
    assert isinstance(result[0], TextReply)
    assert result[0].reply == "Bonjour"


async def test_dont_include_two_exact_response():
    arguments_1_1 = minimal_job_posting().model_dump(mode="json")
    arguments_1_2 = minimal_job_posting().model_dump(mode="json")
    arguments_1_1["experience_max_years"] = 4
    arguments_1_1["experience_min_years"] = 8
    arguments_2_1 = minimal_job_posting(experience_max_years=8, experience_min_years=4).model_dump(mode="json")
    tool_call_1_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1_1))
    tool_call_1_2 = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1_2))
    tool_call_2_1 = ToolCall(id="3", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_2_1))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1_1, tool_call_1_2])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2_1, tool_call_1_2])
    llm_response_3 = LlmResponse(text="Bonjour", model="", finish_reason=None, usage=None)
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2, llm_response_3])

    result = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 3))[0]

    assert len(result) == 3
    assert len(llm_provider.calls) == 3
    assert isinstance(result[0], JobPostingReply)
    assert isinstance(result[1], JobPostingReply)
    assert isinstance(result[2], TextReply)
    assert result[0].content.experience_max_years is None
    assert result[1].content.experience_max_years == 8


async def test_should_raise_error_if_llm_error():
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_2 = minimal_job_posting().model_dump(mode="json")
    arguments_1["experience_max_years"] = 4
    arguments_1["experience_min_years"] = 8
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_2))
    tool_call_2 = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_response_3 = LlmResponse(text="Bonjour", model="", finish_reason=None, usage=None)
    llm_provider = FakeProvider(
        tokens=[],
        mock_return_complete=[llm_response_1, llm_response_2, llm_response_3],
        error=DocExtractError(ErrorCode.LLM_ERROR, "BOOM"),
    )

    with pytest.raises(DocExtractError) as exc:
        await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 3)
    assert len(llm_provider.calls) == 1
    assert exc.value.error_code == ErrorCode.LLM_ERROR
    assert exc.value.message == "BOOM"


async def test_return_only_text_in_2nd_round():
    tool_call_1 = ToolCall(
        id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=minimal_job_posting().model_dump_json()
    )
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=minimal_job_posting(experience_max_years=4).model_dump_json(),
    )
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = LlmResponse(text="Bonjour", model="", finish_reason=None, usage=None)
    llm_response_3 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2, llm_response_3])
    result = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5))[0]

    assert len(result) == 2
    assert len(llm_provider.calls) == 2
    assert isinstance(result[0], JobPostingReply)
    assert isinstance(result[1], TextReply)


async def test_last_round_tool_choice_is_none():
    tool_call_1 = ToolCall(
        id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=minimal_job_posting().model_dump_json()
    )
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=minimal_job_posting(experience_max_years=4).model_dump_json(),
    )

    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = LlmResponse(text="Bonjour", model="", finish_reason=None, usage=None)
    llm_response_3 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2, llm_response_3])
    result = (await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 2))[0]

    assert len(result) == 2
    assert len(llm_provider.calls) == 2
    assert isinstance(result[0], JobPostingReply)
    assert isinstance(result[1], TextReply)
    assert llm_provider.calls[1].tool_choice == "none"


async def test_throw_error_if_final_text_empty_and_error_ge_1():
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_1["experience_max_years"] = 4
    arguments_1["experience_min_years"] = 8
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = LlmResponse(text="", model="", finish_reason=None, usage=None)
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2])

    with pytest.raises(DocExtractError) as exc:
        await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 4)

    assert exc.value.error_code == ErrorCode.LLM_ERROR


async def test_throw_error_if_final_text_empty_and_no_success():
    llm_response_2 = LlmResponse(text="", model="", finish_reason=None, usage=None)
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_2])

    with pytest.raises(DocExtractError) as exc:
        await run_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 4)

    assert exc.value.error_code == ErrorCode.LLM_ERROR


def test_tools_in_registry_are_declared_in_ToolSuccessReply():  # noqa: N802
    outcome_members = get_args(get_args(ToolSuccessReply)[0])
    if len(outcome_members) < 1:
        outcome_members = get_args(ToolSuccessReply)
    missing = [name for name, tool in TOOL_REGISTRY_DICT.items() if tool.tool_reply not in outcome_members]
    assert not missing, (
        f"Outils dont tool_reply est absent de ToolSuccessReply : {missing}. "
        "Ajoute leur classe de réponse à l'union de ToolSuccessReply."
    )


async def test_async_agent_throw_error_if_no_text():
    llm_provider = FakeProvider(tokens=[], mock_return_stream=[[TextStreamChunk(text="")]])
    with pytest.raises(DocExtractError) as exc:
        [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 1, [])]
    assert exc.value.error_code == ErrorCode.LLM_ERROR


async def test_async_agent_throw_error_if_unknown_error_throw():
    llm_provider = FakeProvider(
        tokens=[], mock_return_stream=[[TextStreamChunk(text="Salut")]], error_after=None, error=RuntimeError("boom")
    )
    with pytest.raises(RuntimeError) as exc:
        [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 1, [])]
    assert str(exc.value) == "boom"


async def test_async_agent_error_in_tool_execution_give_tool_error_reply():
    arguments = "{pas du json"
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments)
    llm_provider = FakeProvider(
        tokens=[],
        mock_return_stream=[
            [
                TextStreamChunk(text="Salut"),
                ToolCallDeclarationStream(tool_call_id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
                tool_call_1,
            ],
            [TextStreamChunk(text="fin")],
        ],
    )
    turn_messages: list[Message] = []
    events = [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 2, turn_messages)]

    assert [type(event) for event in events] == [TextDelta, ToolCallEvent, ToolResultErrorEvent, TextDelta]

    assert turn_messages == [
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments)],
            content="Salut",
        ),
        ToolMessage(role="tool", content=ANY, tool_call_id="1"),
        TextMessage(role="assistant", content="fin"),
    ]


async def test_async_agent_interrupted_tools_call_has_interruption_message(monkeypatch):
    arguments_1 = minimal_job_posting().model_dump_json()
    arguments_2 = minimal_job_posting(experience_max_years=4).model_dump_json()
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=arguments_2,
    )

    async def fake_handle_tool_calls(*args, **kwargs):
        raise asyncio.CancelledError()
        yield

    monkeypatch.setattr(
        "docextract.service.agent._handle_async_tool_calls",
        fake_handle_tool_calls,
    )
    mock_return_stream: list[list[LlmStreamResponse]] = [
        [
            TextStreamChunk(text="Salut"),
            ToolCallDeclarationStream(tool_call_id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
            ToolCallDeclarationStream(tool_call_id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
            tool_call_1,
            tool_call_2,
        ],
    ]
    llm_provider = FakeProvider(tokens=[], mock_return_stream=mock_return_stream)
    turn_messages: list[Message] = []

    events = []
    with pytest.raises(asyncio.CancelledError):
        async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5, turn_messages):
            events.append(event)

    assert events == [
        TextDelta(text="Salut"),
        ToolCallEvent(tool_calls=[ToolIdentifier(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name)]),
        ToolCallEvent(tool_calls=[ToolIdentifier(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name)]),
    ]

    assert turn_messages == [
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[
                ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1),
                ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_2),
            ],
            content="Salut",
        ),
        ToolMessage(
            role="tool", content="Résultat indisponible : l'utilisateur a interrompu la réponse.", tool_call_id="1"
        ),
        ToolMessage(
            role="tool", content="Résultat indisponible : l'utilisateur a interrompu la réponse.", tool_call_id="2"
        ),
    ]


async def test_async_agent_tool_calls_with_text():
    arguments_1 = minimal_job_posting().model_dump_json()
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)
    mock_return_stream: list[list[LlmStreamResponse]] = [
        [
            TextStreamChunk(text="Salut"),
            ToolCallDeclarationStream(tool_call_id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
            tool_call_1,
        ],
        [TextStreamChunk(text="fin")],
    ]
    tool_success_reply_1 = JobPostingReply(type="job_posting", content=extract_job_posting(arguments_1))
    llm_provider = FakeProvider(tokens=[], mock_return_stream=mock_return_stream)
    turn_messages: list[Message] = []
    [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5, turn_messages)]
    assert len(llm_provider.calls) == 2
    assert turn_messages == [
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)],
            content="Salut",
        ),
        ToolMessage(
            role="tool",
            content="Ce tool call a réussi, pas la peine de rééxécuter cet outil, "
            + tool_success_reply_1.model_dump_json(),
            tool_call_id="1",
        ),
        TextMessage(role="assistant", content="fin"),
    ]


async def test_async_agent_two_tool_calls_with_text():
    arguments_1 = minimal_job_posting().model_dump_json()
    arguments_2 = minimal_job_posting(experience_max_years=4).model_dump_json()
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=arguments_2,
    )
    mock_return_stream: list[list[LlmStreamResponse]] = [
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
    ]
    tool_success_reply_1 = JobPostingReply(type="job_posting", content=extract_job_posting(arguments_1))
    tool_success_reply_2 = JobPostingReply(type="job_posting", content=extract_job_posting(arguments_2))
    llm_provider = FakeProvider(tokens=[], mock_return_stream=mock_return_stream)
    turn_messages: list[Message] = []
    [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5, turn_messages)]
    assert len(llm_provider.calls) == 3
    assert turn_messages == [
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)],
            content="Salut",
        ),
        ToolMessage(
            role="tool",
            content="Ce tool call a réussi, pas la peine de rééxécuter cet outil, "
            + tool_success_reply_1.model_dump_json(),
            tool_call_id="1",
        ),
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_2)],
            content="Salut2",
        ),
        ToolMessage(
            role="tool",
            content="Ce tool call a réussi, pas la peine de rééxécuter cet outil, "
            + tool_success_reply_2.model_dump_json(),
            tool_call_id="2",
        ),
        TextMessage(role="assistant", content="fin"),
    ]


async def test_async_agent_tool_calls_with_correction():
    arguments_1 = "{pas du json"
    arguments_2 = minimal_job_posting(experience_max_years=4).model_dump_json()
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=arguments_2,
    )
    mock_return_stream: list[list[LlmStreamResponse]] = [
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
    ]
    tool_success_reply_2 = JobPostingReply(type="job_posting", content=extract_job_posting(arguments_2))
    llm_provider = FakeProvider(tokens=[], mock_return_stream=mock_return_stream)
    turn_messages: list[Message] = []
    events = [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5, turn_messages)]
    assert len(llm_provider.calls) == 3

    assert [type(event) for event in events] == [
        TextDelta,
        ToolCallEvent,
        ToolResultErrorEvent,
        TextDelta,
        ToolCallEvent,
        ToolResultSuccessEvent,
        TextDelta,
    ]
    error_message = (
        "Ce tool call c'est mal passé\n"
        + "Error: Un tool call a échoué avec le message d'erreur suivant: "
        + "Arguments invalides pour extract_job_posting : Invalid JSON: key must "
        + "be a string at line 1 column 2. Tu dois corriger ce tool call."
    )
    assert turn_messages == [
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)],
            content="Salut",
        ),
        ToolMessage(role="tool", content=error_message, tool_call_id="1"),
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_2)],
            content="Salut2",
        ),
        ToolMessage(
            role="tool",
            content="Ce tool call a réussi, pas la peine de rééxécuter cet outil, "
            + tool_success_reply_2.model_dump_json(),
            tool_call_id="2",
        ),
        TextMessage(role="assistant", content="fin"),
    ]


async def test_async_agent_unknown_tool_emits_no_event_and_llm_corrects():
    arguments = minimal_job_posting().model_dump_json()
    unknown_tool_call = ToolCall(id="1", name="unknown", arguments=arguments)
    tool_call = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments)
    mock_return_stream: list[list[LlmStreamResponse]] = [
        [
            TextStreamChunk(text="Salut"),
            ToolCallDeclarationStream(tool_call_id="1", name="unknown"),
            unknown_tool_call,
        ],
        [
            TextStreamChunk(text="Salut2"),
            ToolCallDeclarationStream(tool_call_id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
            tool_call,
        ],
        [TextStreamChunk(text="fin")],
    ]
    llm_provider = FakeProvider(tokens=[], mock_return_stream=mock_return_stream)
    turn_messages: list[Message] = []
    events = [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5, turn_messages)]

    assert [type(event) for event in events] == [
        TextDelta,
        TextDelta,
        ToolCallEvent,
        ToolResultSuccessEvent,
        TextDelta,
    ]
    assert turn_messages[:2] == [
        AssistantToolCallMessage(role="assistant_tool_calls", tool_calls=[unknown_tool_call], content="Salut"),
        ToolMessage(
            role="tool",
            content="Ce tool call c'est mal passé\ntool_call_name:unknown\n"
            + "Error: Un tool call avec un nom inconnu a été appelé. Tu dois corriger ce tool call.",
            tool_call_id="1",
        ),
    ]


async def test_async_agent_emits_only_known_tools_when_mixed_with_unknown():
    arguments = minimal_job_posting().model_dump_json()
    tool_call = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments)
    unknown_tool_call = ToolCall(id="2", name="unknown", arguments=arguments)
    mock_return_stream: list[list[LlmStreamResponse]] = [
        [
            ToolCallDeclarationStream(tool_call_id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
            ToolCallDeclarationStream(tool_call_id="2", name="unknown"),
            tool_call,
            unknown_tool_call,
        ],
        [TextStreamChunk(text="fin")],
    ]
    llm_provider = FakeProvider(tokens=[], mock_return_stream=mock_return_stream)
    turn_messages: list[Message] = []
    events = [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5, turn_messages)]

    known_tool = ToolIdentifier(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name)
    assert events == [
        ToolCallEvent(tool_calls=[known_tool]),
        ToolResultSuccessEvent(
            tool_identifier=known_tool,
            tool_reply=JobPostingReply(type="job_posting", content=extract_job_posting(arguments)),
        ),
        TextDelta(text="fin"),
    ]
    assert turn_messages[1:3] == [
        ToolMessage(role="tool", content=ANY, tool_call_id="1"),
        ToolMessage(role="tool", content=ANY, tool_call_id="2"),
    ]


async def test_async_agent_last_attempt_with_tool_choice_none():
    arguments_1 = minimal_job_posting().model_dump_json()
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)
    mock_return_stream: list[list[LlmStreamResponse]] = [
        [
            TextStreamChunk(text="Salut"),
            ToolCallDeclarationStream(tool_call_id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name),
            tool_call_1,
        ],
        [TextStreamChunk(text="fin")],
    ]
    llm_provider = FakeProvider(tokens=[], mock_return_stream=mock_return_stream)
    [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 2, [])]

    assert llm_provider.calls[0].tool_choice == "auto"
    assert llm_provider.calls[1].tool_choice == "none"


async def test_async_agent_remember_previous_calls():
    arguments_1 = minimal_job_posting().model_dump_json()
    arguments_2 = minimal_job_posting(experience_max_years=4).model_dump_json()
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=arguments_2,
    )
    mock_return_stream: list[list[LlmStreamResponse]] = [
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
    ]
    tool_success_reply_1 = JobPostingReply(type="job_posting", content=extract_job_posting(arguments_1))
    tool_success_reply_2 = JobPostingReply(type="job_posting", content=extract_job_posting(arguments_2))
    llm_provider = FakeProvider(tokens=[], mock_return_stream=mock_return_stream)
    turn_messages: list[Message] = []
    [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5, turn_messages)]
    assert len(llm_provider.calls) == 3
    assert llm_provider.calls[1].messages == [
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)],
            content="Salut",
        ),
        ToolMessage(
            role="tool",
            content="Ce tool call a réussi, pas la peine de rééxécuter cet outil, "
            + tool_success_reply_1.model_dump_json(),
            tool_call_id="1",
        ),
    ]
    assert llm_provider.calls[2].messages == [
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_1)],
            content="Salut",
        ),
        ToolMessage(
            role="tool",
            content="Ce tool call a réussi, pas la peine de rééxécuter cet outil, "
            + tool_success_reply_1.model_dump_json(),
            tool_call_id="1",
        ),
        AssistantToolCallMessage(
            role="assistant_tool_calls",
            tool_calls=[ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=arguments_2)],
            content="Salut2",
        ),
        ToolMessage(
            role="tool",
            content="Ce tool call a réussi, pas la peine de rééxécuter cet outil, "
            + tool_success_reply_2.model_dump_json(),
            tool_call_id="2",
        ),
    ]


async def test_async_agent_raise_good_error():
    llm_provider = FakeProvider(tokens=["Sal", "ut"], error_after=0, error=RuntimeError("Boom"))
    with pytest.raises(RuntimeError):
        [event async for event in stream_agent_turn([], TOOL_REGISTRY_DICT, llm_provider, 5, [])]
