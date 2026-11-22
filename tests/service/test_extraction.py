import json
from dataclasses import replace

import pytest
from tests.fake_llm import FakeProvider
from tests.llm_helper import get_llm_response_with_tool_calls
from tests.models.test_job_posting import minimal_job_posting

from docextract.core.config.settings import get_settings
from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import ToolCall
from docextract.models.extract import JobPostingReply, TextReply, ToolErrorReply
from docextract.service.extraction import extract
from docextract.tools.extract_job_posting import EXTRACT_JOB_POSTING_TOOL_DEFINITION


@pytest.fixture
def max_loop_attempt():
    return get_settings().llm.max_tool_attempt


async def test_extract_sends_tool_to_provider(max_loop_attempt):
    llm_provider = FakeProvider(tokens=["Bon", "jour"])
    await extract([], llm_provider, max_loop_attempt)
    call = llm_provider.calls[0]
    assert call.tool_definitions == [EXTRACT_JOB_POSTING_TOOL_DEFINITION]
    assert call.tool_choice == "auto"


async def test_extract_return_only_text(max_loop_attempt):
    llm_provider = FakeProvider(tokens=["Bon", "jour"])
    res = await extract([], llm_provider, max_loop_attempt)
    assert res == [TextReply(reply="Bonjour")]


async def test_extract_return_tool_call(max_loop_attempt):
    tool_call = ToolCall(
        "1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=minimal_job_posting().model_dump_json()
    )
    llm_provider = FakeProvider(tokens=[], tool_calls=[tool_call])
    res = await extract([], llm_provider, max_loop_attempt)
    assert res == [JobPostingReply(job_posting=minimal_job_posting())]


async def test_extract_return_2_tool_calls(max_loop_attempt):
    tool_call_1 = ToolCall(
        id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=minimal_job_posting().model_dump_json()
    )
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=minimal_job_posting(experience_max_years=4).model_dump_json(),
    )

    llm_provider = FakeProvider(tokens=[], tool_calls=[tool_call_1, tool_call_2])
    res = await extract([], llm_provider, max_loop_attempt)
    assert res == [
        JobPostingReply(job_posting=minimal_job_posting()),
        JobPostingReply(job_posting=minimal_job_posting(experience_max_years=4)),
    ]


async def test_extract_unknown_function_return_error_reply(max_loop_attempt):
    tool_call = ToolCall(
        id="2", name="unknown", arguments=minimal_job_posting(experience_max_years=4).model_dump_json()
    )

    llm_provider = FakeProvider(tokens=[], tool_calls=[tool_call])

    result = await extract([], llm_provider, max_loop_attempt)

    assert len(result) == 1
    assert isinstance(result[0], ToolErrorReply)
    assert result[0].tool_call_name == "unknown"


async def test_extract_bad_args_return_error_reply(max_loop_attempt):
    arguments = minimal_job_posting().model_dump(mode="json")
    arguments["experience_max_years"] = 4
    arguments["experience_min_years"] = 8
    tool_call = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments))

    llm_provider = FakeProvider(tokens=[], tool_calls=[tool_call])

    result = await extract([], llm_provider, max_loop_attempt)

    assert len(result) == 1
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
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2])

    result = await extract([], llm_provider, 3)

    assert len(result) == 1
    assert len(llm_provider.calls) == 2
    assert llm_provider.calls[1].messages[-2]["role"] == "assistant_tool_calls"
    assert llm_provider.calls[1].messages[-1]["role"] == "tool"
    assert isinstance(result[0], JobPostingReply)


async def test_failed_tool_call():
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_1["experience_max_years"] = 4
    arguments_1["experience_min_years"] = 8
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    tool_call_2 = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2])

    result = await extract([], llm_provider, 2)

    assert len(result) == 1
    assert len(llm_provider.calls) == 2
    assert llm_provider.calls[1].messages[-2]["role"] == "assistant_tool_calls"
    assert llm_provider.calls[1].messages[-1]["role"] == "tool"
    assert isinstance(result[0], ToolErrorReply)


async def test_do_one_loop_if_tool_calls_succeed(max_loop_attempt):
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_2 = minimal_job_posting().model_dump(mode="json")
    arguments_1["experience_max_years"] = 4
    arguments_1["experience_min_years"] = 8
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_2))
    tool_call_2 = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2])

    result = await extract([], llm_provider, max_loop_attempt)

    assert len(result) == 1
    assert len(llm_provider.calls) == 1
    assert isinstance(result[0], JobPostingReply)


async def test_return_text_if_no_tool(max_loop_attempt):
    llm_provider = FakeProvider(tokens=["Bon", "jour"])

    result = await extract([], llm_provider, max_loop_attempt)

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
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2])

    result = await extract([], llm_provider, 2)

    assert len(result) == 2
    assert len(llm_provider.calls) == 2
    assert isinstance(result[0], JobPostingReply)
    assert isinstance(result[1], JobPostingReply)
    assert result[0].job_posting.experience_max_years is None
    assert result[1].job_posting.experience_max_years == 8


async def test_should_raise_error_if_llm_error():
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_2 = minimal_job_posting().model_dump(mode="json")
    arguments_1["experience_max_years"] = 4
    arguments_1["experience_min_years"] = 8
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_2))
    tool_call_2 = ToolCall(id="2", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[tool_call_2])
    llm_provider = FakeProvider(
        tokens=[],
        mock_return_complete=[llm_response_1, llm_response_2],
        error=DocExtractError(ErrorCode.LLM_ERROR, "BOOM"),
    )

    with pytest.raises(DocExtractError) as exc:
        await extract([], llm_provider, 2)
    assert len(llm_provider.calls) == 1
    assert exc.value.error_code == ErrorCode.LLM_ERROR
    assert exc.value.message == "BOOM"


async def test_return_text_in_2nd_round():
    arguments_1 = minimal_job_posting().model_dump(mode="json")
    arguments_1["experience_max_years"] = 4
    arguments_1["experience_min_years"] = 8
    tool_call_1 = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments_1))
    llm_response_1 = get_llm_response_with_tool_calls(tool_calls=[tool_call_1])
    llm_response_2 = get_llm_response_with_tool_calls(tool_calls=[])
    llm_response_2 = replace(llm_response_2, text="Bonjour")
    llm_provider = FakeProvider(tokens=[], mock_return_complete=[llm_response_1, llm_response_2])

    result = await extract([], llm_provider, 2)
    assert len(result) == 2
    assert len(llm_provider.calls) == 2
    assert isinstance(result[0], ToolErrorReply)
    assert isinstance(result[1], TextReply)
    assert result[1].reply == "Bonjour"
