import pytest
from openai import OpenAIError, omit
from pydantic import BaseModel, create_model
from tests.fake_llm import FakeLLM, ToolCallChunk

from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.openai_provider import OpenAIProvider
from docextract.llm.types import (
    TextMessage,
    TextStreamChunk,
    ToolCall,
    ToolCallDeclarationStream,
    ToolCallStream,
    ToolDefinition,
)
from docextract.mapper.llm.open_ai import map_tool_definition_to_open_ai_tool

MESSAGES: list[TextMessage] = [TextMessage(role="system", content="x")]


def get_ping_tool() -> tuple[type[BaseModel], BaseModel, ToolDefinition, str]:
    ping_model = create_model(
        "Ping",
        host=(str, ...),
        port=(int, 80),
    )
    expected = ping_model(host="example.com")
    tool = ToolDefinition(parameters=ping_model, name="ping", description="Teste une connexion.")
    arguments = expected.model_dump_json()
    return ping_model, expected, tool, arguments


async def test_stream_skips_empty_chunk_and_yield_text():
    provider = OpenAIProvider(FakeLLM(["Bon", "jour"]), model="mymodel")  # type: ignore[arg-type]
    assert [t async for t in provider.stream(MESSAGES)] == [TextStreamChunk(text="Bon"), TextStreamChunk(text="jour")]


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


async def test_stream_fake_llm_called_with_omit_for_tools():
    fake_llm = FakeLLM(["Bon", "jour"])
    provider = OpenAIProvider(fake_llm, model="mymodel")  # type: ignore[arg-type]
    assert [t async for t in provider.stream(MESSAGES)] == [TextStreamChunk(text="Bon"), TextStreamChunk(text="jour")]
    assert fake_llm.calls[0].tool_definitions is omit
    assert fake_llm.calls[0].tool_choice is omit


async def test_complete_fake_llm_called_with_omit_for_tools():
    fake_llm = FakeLLM(["Bon", "jour"])
    provider = OpenAIProvider(fake_llm, model="mymodel")  # type: ignore[arg-type]
    await provider.complete(MESSAGES)
    assert fake_llm.calls[0].tool_definitions is omit
    assert fake_llm.calls[0].tool_choice is omit


async def test_complete_fake_llm_call_with_tool():
    ping_model, expected, tool, arguments = get_ping_tool()
    fake_llm = FakeLLM(
        ["Bon", "jour"], tool_calls=[ToolCall(id="1", name="ping", arguments=expected.model_dump_json())]
    )
    provider = OpenAIProvider(fake_llm, model="mymodel")  # type: ignore[arg-type]
    await provider.complete(MESSAGES, tools=[tool], tool_choice="required")
    assert fake_llm.calls[0].tool_definitions == [map_tool_definition_to_open_ai_tool(tool)]
    assert fake_llm.calls[0].tool_definitions[0]["function"]["name"] == "ping"
    assert fake_llm.calls[0].tool_definitions[0]["function"]["description"] == "Teste une connexion."
    assert fake_llm.calls[0].tool_definitions[0]["function"]["parameters"] == ping_model.model_json_schema()
    assert fake_llm.calls[0].tool_choice == "required"


async def test_recompose_tools():
    _, _, tool, arguments = get_ping_tool()
    arguments1 = arguments[: len(arguments) // 2]
    arguments2 = arguments[len(arguments) // 2 :]
    fake_llm = FakeLLM(
        ["Bon", "jour"],
        tool_calls_chunks=[
            ToolCallChunk(index=0, tool_call_id="1", name="ping", arguments=None),
            ToolCallChunk(index=0, tool_call_id=None, name=None, arguments=arguments1),
            ToolCallChunk(index=0, tool_call_id=None, name=None, arguments=arguments2),
        ],
    )
    provider = OpenAIProvider(fake_llm, model="mymodel")  # type: ignore[arg-type]
    events = [event async for event in provider.stream(MESSAGES, tools=[tool], tool_choice="required")]
    assert events == [
        TextStreamChunk(text="Bon"),
        TextStreamChunk(text="jour"),
        ToolCallDeclarationStream(tool_call_id="1", name="ping"),
        ToolCallStream(id="1", name="ping", arguments=arguments),
    ]


async def test_doesnt_replicate_tool_calls():
    _, _, tool, arguments = get_ping_tool()
    arguments1 = arguments[: len(arguments) // 2]
    arguments2 = arguments[len(arguments) // 2 :]
    fake_llm = FakeLLM(
        ["Bon", "jour"],
        tool_calls_chunks=[
            ToolCallChunk(index=0, tool_call_id="1", name="ping", arguments=None),
            ToolCallChunk(index=0, tool_call_id="1", name="ping", arguments=arguments1),
            ToolCallChunk(index=0, tool_call_id="1", name="ping", arguments=arguments2),
        ],
    )
    provider = OpenAIProvider(fake_llm, model="mymodel")  # type: ignore[arg-type]
    events = [event async for event in provider.stream(MESSAGES, tools=[tool], tool_choice="required")]
    assert events == [
        TextStreamChunk(text="Bon"),
        TextStreamChunk(text="jour"),
        ToolCallDeclarationStream(tool_call_id="1", name="ping"),
        ToolCallStream(id="1", name="ping", arguments=arguments),
    ]


async def test_emit_and_announce_in_the_same_time():
    _, _, tool, arguments = get_ping_tool()
    fake_llm = FakeLLM(
        ["Bon", "jour"],
        tool_calls_chunks=[
            ToolCallChunk(index=0, tool_call_id="1", name="ping", arguments=arguments),
        ],
    )
    provider = OpenAIProvider(fake_llm, model="mymodel")  # type: ignore[arg-type]
    events = [event async for event in provider.stream(MESSAGES, tools=[tool], tool_choice="required")]
    assert events == [
        TextStreamChunk(text="Bon"),
        TextStreamChunk(text="jour"),
        ToolCallDeclarationStream(tool_call_id="1", name="ping"),
        ToolCallStream(id="1", name="ping", arguments=arguments),
    ]


async def test_many_tools():
    _, _, tool, arguments = get_ping_tool()
    fake_llm = FakeLLM(
        ["Bon", "jour"],
        tool_calls_chunks=[
            ToolCallChunk(index=0, tool_call_id="1", name="ping", arguments=arguments),
            ToolCallChunk(index=1, tool_call_id="2", name="ping", arguments=arguments),
        ],
    )
    provider = OpenAIProvider(fake_llm, model="mymodel")  # type: ignore[arg-type]
    events = [event async for event in provider.stream(MESSAGES, tools=[tool], tool_choice="required")]
    assert events == [
        TextStreamChunk(text="Bon"),
        TextStreamChunk(text="jour"),
        ToolCallDeclarationStream(tool_call_id="1", name="ping"),
        ToolCallDeclarationStream(tool_call_id="2", name="ping"),
        ToolCallStream(id="1", name="ping", arguments=arguments),
        ToolCallStream(id="2", name="ping", arguments=arguments),
    ]


async def test_tool_without_arg():
    _, _, tool, arguments = get_ping_tool()
    fake_llm = FakeLLM(
        ["Bon", "jour"],
        tool_calls_chunks=[
            ToolCallChunk(index=0, tool_call_id="1", name="ping", arguments=None),
        ],
    )
    provider = OpenAIProvider(fake_llm, model="mymodel")  # type: ignore[arg-type]
    events = [event async for event in provider.stream(MESSAGES, tools=[tool], tool_choice="required")]
    assert events == [
        TextStreamChunk(text="Bon"),
        TextStreamChunk(text="jour"),
        ToolCallDeclarationStream(tool_call_id="1", name="ping"),
        ToolCallStream(id="1", name="ping", arguments=""),
    ]
