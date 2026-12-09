from collections.abc import Sequence
from typing import Literal, assert_never, cast

from openai.types.chat import (
    ChatCompletion,
    ChatCompletionAssistantMessageParam,
    ChatCompletionFunctionToolParam,
    ChatCompletionMessageFunctionToolCallParam,
    ChatCompletionMessageParam,
    ChatCompletionNamedToolChoiceParam,
    ChatCompletionToolMessageParam,
)
from openai.types.shared_params import FunctionDefinition

from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import LlmResponse, LlmUsage, Message, ToolCall, ToolDefinition


def map_chat_completion_to_llm_usage(chat_completion: ChatCompletion) -> LlmUsage | None:
    if chat_completion.usage is None:
        return None
    reasoning_tokens = (
        chat_completion.usage.completion_tokens_details.reasoning_tokens
        if chat_completion.usage.completion_tokens_details is not None
        else None
    )
    return LlmUsage(
        prompt_tokens=chat_completion.usage.prompt_tokens,
        completion_tokens=chat_completion.usage.completion_tokens,
        reasoning_tokens=reasoning_tokens,
        total_tokens=chat_completion.usage.total_tokens,
    )


def map_chat_completion_to_tool_calls(chat_completion: ChatCompletion) -> list[ToolCall]:
    llm_tool_calls = chat_completion.choices[0].message.tool_calls
    finish_reason = chat_completion.choices[0].finish_reason
    if finish_reason == "tool_calls" and (llm_tool_calls is None or len(llm_tool_calls) == 0):
        raise DocExtractError(
            ErrorCode.LLM_ERROR, "Le llm veut faire un appel d'outil mais n'a pas fourni d'appel d'outils"
        )
    if llm_tool_calls is None:
        return []
    return [
        ToolCall(id=call.id, name=call.function.name, arguments=call.function.arguments)
        for call in llm_tool_calls
        if call.type == "function"
    ]


def map_chat_completion_to_llm_response(chat_completion: ChatCompletion) -> LlmResponse:
    llm_usage = map_chat_completion_to_llm_usage(chat_completion)
    tool_calls = map_chat_completion_to_tool_calls(chat_completion)
    return LlmResponse(
        text=chat_completion.choices[0].message.content or "",
        model=chat_completion.model,
        finish_reason=FinishReasonEnum(chat_completion.choices[0].finish_reason),
        usage=llm_usage,
        tool_calls=tool_calls,
    )


def map_tool_definition_to_open_ai_tool(tool: ToolDefinition) -> ChatCompletionFunctionToolParam:
    return ChatCompletionFunctionToolParam(
        type="function",
        function=FunctionDefinition(
            name=tool.name, description=tool.description, parameters=tool.parameters.model_json_schema()
        ),
    )


def map_tool_call_to_open_ai_tool_call(tool_call: ToolCall) -> ChatCompletionMessageFunctionToolCallParam:
    return ChatCompletionMessageFunctionToolCallParam(
        id=tool_call.id,
        type="function",
        function={"name": tool_call.name, "arguments": tool_call.arguments},
    )


def map_tool_choice_to_open_ai_tool(
    tool: ToolDefinition | Literal["auto", "required", "none"],
) -> ChatCompletionNamedToolChoiceParam | Literal["auto", "required", "none"]:

    return (
        ChatCompletionNamedToolChoiceParam(type="function", function={"name": tool.name})
        if isinstance(tool, ToolDefinition)
        else tool
    )


def map_messages_to_open_ai_messages(messages: Sequence[Message]) -> list[ChatCompletionMessageParam]:
    open_ai_message: list[ChatCompletionMessageParam] = []
    for message in messages:
        if message["role"] == "system" or message["role"] == "user" or message["role"] == "assistant":
            open_ai_message.append(cast(ChatCompletionMessageParam, message))
        elif message["role"] == "tool":
            open_ai_message.append(
                ChatCompletionToolMessageParam(
                    role="tool", tool_call_id=message["tool_call_id"], content=message["content"]
                )
            )
        elif message["role"] == "assistant_tool_calls":
            open_ai_message.append(
                ChatCompletionAssistantMessageParam(
                    role="assistant",
                    tool_calls=[map_tool_call_to_open_ai_tool_call(tool_call) for tool_call in message["tool_calls"]],
                    content=message["content"],
                )
            )
        else:
            assert_never(message)

    return open_ai_message
