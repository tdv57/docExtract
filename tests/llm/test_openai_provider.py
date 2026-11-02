import pytest
from openai import OpenAIError
from tests.fake_llm import FakeLLM

from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.openai_provider import OpenAIProvider
from docextract.llm.types import Message

MESSAGES: list[Message] = [Message(role="system", content="x")]


async def test_stream_skips_empty_chunk_and_yield_text():
    provider = OpenAIProvider(FakeLLM(["Bon", "jour"]), model="mymodel")  # type: ignore[arg-type]
    assert [t async for t in provider.stream(MESSAGES)] == ["Bon", "jour"]


async def test_stream_translates_sdk_error_to_llm_error():
    provider = OpenAIProvider(FakeLLM(tokens=[], error=OpenAIError("boom")), model="mymodel")  # type: ignore[arg-type]
    with pytest.raises(DocExtractError) as exc:
        [t async for t in provider.stream(MESSAGES)]
    assert exc.value.message == "boom"
    assert exc.value.error_code == ErrorCode.LLM_ERROR


async def test_complete_maps_response():
    provider = OpenAIProvider(FakeLLM(["Bon", "jour"]), model="mymodel")  # type: ignore[arg-type]
    response = await provider.complete(MESSAGES)
    assert response.text == "Bonjour"
    assert response.model == "mymodel"
    assert response.finish_reason == FinishReasonEnum("stop")
    assert response.usage is not None
    assert response.usage.prompt_tokens == 2
    assert response.usage.reasoning_tokens is None
    assert response.usage.completion_tokens == 5
    assert response.usage.total_tokens == 7


async def test_complete_translates_sdk_error_to_llm_error():
    provider = OpenAIProvider(FakeLLM(tokens=[], error=OpenAIError("boom")), model="mymodel")  # type: ignore[arg-type]
    with pytest.raises(DocExtractError) as exc:
        await provider.complete(MESSAGES)
    assert exc.value.message == "boom"
    assert exc.value.error_code == ErrorCode.LLM_ERROR
