from collections.abc import AsyncGenerator
from contextlib import aclosing

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm import LlmProvider, Message
from docextract.llm.types import LlmResponse
from docextract.models import Done, Error, TextDelta
from docextract.models.chat_event import ChatEventData, ContextEvent
from docextract.service.context import truncate_history
from docextract.service.history import History, get_history


async def stream_chat(
    message: Message,
    conversation_id: str,
    llm_provider: LlmProvider,
    system_prompt: Message,
    max_context_tokens: int,
    threshold_max_context_tokens: float,
) -> AsyncGenerator[ChatEventData, None]:

    assistant_text = ""
    history: History = get_history(conversation_id, system_prompt, max_context_tokens, threshold_max_context_tokens)
    n_message_removed_finally = 0
    try:
        (messages, n_message_removed) = truncate_history(history, message)
        n_message_removed_finally = n_message_removed
        if n_message_removed > 0:
            yield ContextEvent(message=f"{n_message_removed} messages ont été enlevé de l'historique")
        async with aclosing(llm_provider.stream(messages)) as stream:
            async for delta in stream:
                assistant_text += delta
                yield TextDelta(text=delta)
    except DocExtractError as e:
        if e.error_code not in {ErrorCode.LLM_ERROR, ErrorCode.CONTEXT_ERROR}:
            raise
        yield Error(message=e.message)
        return
    finally:
        if assistant_text != "":
            history.apply_round(
                user_message=message,
                assistant_message=Message(role="assistant", content=assistant_text),
                n_message_removed=n_message_removed_finally,
            )
    yield Done()


async def complete_chat(
    message: Message,
    conversation_id: str,
    llm_provider: LlmProvider,
    system_prompt: Message,
    max_context_tokens: int,
    threshold_max_context_tokens: float,
) -> LlmResponse:
    history: History = get_history(conversation_id, system_prompt, max_context_tokens, threshold_max_context_tokens)
    (messages, n_message_removed) = truncate_history(history, message)
    assistant_message = await llm_provider.complete(messages)
    history.apply_round(message, Message(role="assistant", content=assistant_message.text), n_message_removed)
    return assistant_message
