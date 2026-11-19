import json

import pytest
from tests.fake_llm import FakeProvider
from tests.models.test_job_posting import minimal_job_posting

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import ToolCall
from docextract.models.extract import JobPostingReply, TextReply
from docextract.service.extraction import extract
from docextract.tools.extract_job_posting import EXTRACT_JOB_POSTING_TOOL_DEFINITION


async def test_extract_sends_tool_to_provider():
    llm_provider = FakeProvider(tokens=["Bon", "jour"])
    await extract([], llm_provider)
    call = llm_provider.calls[0]
    assert call.tool_definitions == [EXTRACT_JOB_POSTING_TOOL_DEFINITION]
    assert call.tool_choice == "auto"


async def test_extract_return_only_text():
    llm_provider = FakeProvider(tokens=["Bon", "jour"])
    res = await extract([], llm_provider)
    assert res == [TextReply(reply="Bonjour")]


async def test_extract_return_tool_call():
    tool_call = ToolCall(
        "1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=minimal_job_posting().model_dump_json()
    )
    llm_provider = FakeProvider(tokens=[], tool_calls=[tool_call])
    res = await extract([], llm_provider)
    assert res == [JobPostingReply(job_posting=minimal_job_posting())]


async def test_extract_return_2_tool_calls():
    tool_call_1 = ToolCall(
        id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=minimal_job_posting().model_dump_json()
    )
    tool_call_2 = ToolCall(
        id="2",
        name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name,
        arguments=minimal_job_posting(experience_max_years=4).model_dump_json(),
    )

    llm_provider = FakeProvider(tokens=[], tool_calls=[tool_call_1, tool_call_2])
    res = await extract([], llm_provider)
    assert res == [
        JobPostingReply(job_posting=minimal_job_posting()),
        JobPostingReply(job_posting=minimal_job_posting(experience_max_years=4)),
    ]


async def test_extract_unknown_function_raise_error():
    tool_call = ToolCall(
        id="2", name="unknown", arguments=minimal_job_posting(experience_max_years=4).model_dump_json()
    )

    llm_provider = FakeProvider(tokens=[], tool_calls=[tool_call])
    with pytest.raises(DocExtractError) as exc:
        await extract([], llm_provider)

    assert exc.value.error_code == ErrorCode.TOOL_CALL_ERROR


async def test_extract_bad_args_raise_error():
    arguments = minimal_job_posting().model_dump(mode="json")
    arguments["experience_max_years"] = 4
    arguments["experience_min_years"] = 8
    tool_call = ToolCall(id="1", name=EXTRACT_JOB_POSTING_TOOL_DEFINITION.name, arguments=json.dumps(arguments))

    llm_provider = FakeProvider(tokens=[], tool_calls=[tool_call])
    with pytest.raises(DocExtractError) as exc:
        await extract([], llm_provider)

    assert exc.value.error_code == ErrorCode.TOOL_CALL_ERROR
