from openai.types.chat import ChatCompletion

from docextract.enums.finish_reason_enum import FinishReasonEnum
from docextract.llm.types import LlmResponse, LlmUsage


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


def map_chat_completion_to_llm_response(chat_completion: ChatCompletion) -> LlmResponse:
    llm_usage = map_chat_completion_to_llm_usage(chat_completion)
    return LlmResponse(
        text=chat_completion.choices[0].message.content or "",
        model=chat_completion.model,
        finish_reason=FinishReasonEnum(chat_completion.choices[0].finish_reason),
        usage=llm_usage,
    )
