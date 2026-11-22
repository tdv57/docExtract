import pytest
from tests.llm_helper import make_chat_completion

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.mapper.llm.open_ai import map_chat_completion_to_tool_calls


def test_map_chat_completion_to_tool_calls_is_empty_raise_error():
    completion = make_chat_completion(finish_reason="tool_calls", tool_calls=[])

    with pytest.raises(DocExtractError) as exc_info:
        map_chat_completion_to_tool_calls(completion)

    assert exc_info.value.error_code == ErrorCode.LLM_ERROR


def test_map_chat_completion_to_tool_calls_is_none_raise_error():
    completion = make_chat_completion(finish_reason="tool_calls", tool_calls=None)

    with pytest.raises(DocExtractError) as exc_info:
        map_chat_completion_to_tool_calls(completion)

    assert exc_info.value.error_code == ErrorCode.LLM_ERROR
