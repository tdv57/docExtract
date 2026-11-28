from typing import Any, Literal

from openai.types.chat import ChatCompletion

from docextract.core.tokenizer import get_tokenizer
from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.llm.types import AssistantToolCallMessage, LlmResponse, TextMessage, ToolCall, ToolMessage
from docextract.service.context import PER_MESSAGE_OVERHEAD


def get_message_with_n_tokens(
    n_tokens: int, role: Literal["system", "user", "assistant", "tool", "assistant_tool_calls"], tag: str = ""
):
    tokenizer = get_tokenizer()
    token_id = tokenizer.encode_single_token(" a")
    tag_encoded = tokenizer.encode(tag, disallowed_special=())
    if len(tag_encoded) > n_tokens - PER_MESSAGE_OVERHEAD:
        raise ValueError("Le nombre de tokens produit par le tag est plus grand que le nombre de tokens demandé")
    tag_encoded_len = len(tag_encoded)
    text_tokenized = tag_encoded + ([token_id] * (n_tokens - tag_encoded_len - PER_MESSAGE_OVERHEAD))
    text = tokenizer.decode(text_tokenized)
    assert len(tokenizer.encode(text, disallowed_special=())) == n_tokens - PER_MESSAGE_OVERHEAD, (
        f"le texte ne se re-tokenise pas en {n_tokens} tokens mais en {len(tokenizer.encode(text))}"
    )
    if role == "system" or role == "user" or role == "assistant":
        return TextMessage(role=role, content=text)
    elif role == "tool":
        return ToolMessage(role=role, content=text, tool_call_id="test")
    else:
        raise ValueError("Not implemented")


def make_chat_completion(*, finish_reason: str, tool_calls: list[dict[Any, Any]] | None) -> ChatCompletion:
    return ChatCompletion.model_validate(
        {
            "id": "chatcmpl-1",
            "object": "chat.completion",
            "created": 0,
            "model": "test-model",
            "choices": [
                {
                    "index": 0,
                    "finish_reason": finish_reason,
                    "message": {"role": "assistant", "content": None, "tool_calls": tool_calls},
                }
            ],
        }
    )


def get_llm_response_with_tool_calls(tool_calls: list[ToolCall]) -> LlmResponse:
    return LlmResponse(text="", model="model", finish_reason=FinishReasonEnum.stop, usage=None, tool_calls=tool_calls)


def make_assistant_tool_calls(arguments: list[str]) -> AssistantToolCallMessage:
    tool_calls: list[ToolCall] = [ToolCall(id="", name="", arguments=argument) for argument in arguments]

    return AssistantToolCallMessage(role="assistant_tool_calls", tool_calls=tool_calls, content="")
