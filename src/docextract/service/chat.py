from collections.abc import AsyncGenerator
from contextlib import aclosing

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm import LlmProvider, Message
from docextract.llm.types import LlmResponse
from docextract.models import Done, Error, TextDelta
from docextract.models.chat_event import ChatEventData
from docextract.service.history import get_history


async def stream_chat(
    message: Message, conversation_id: str, llm_provider: LlmProvider, system_prompt: Message
) -> AsyncGenerator[ChatEventData, None]:
    history: list[Message] = get_history(conversation_id, system_prompt)
    messages = [*history, message]
    assistant_text = ""
    try:
        async with aclosing(llm_provider.stream(messages)) as stream:
            async for delta in stream:
                assistant_text += delta
                yield TextDelta(text=delta)
    except DocExtractError as e:
        if e.error_code != ErrorCode.LLM_ERROR:
            raise
        yield Error(message=e.message)
        return
    history.append(message)
    history.append(Message(role="assistant", content=assistant_text))
    yield Done()


async def complete_chat(
    message: Message, conversation_id: str, llm_provider: LlmProvider, system_prompt: Message
) -> LlmResponse:
    history: list[Message] = get_history(conversation_id, system_prompt)
    messages = [*history, message]
    assistant_message = await llm_provider.complete(messages)
    history.append(message)
    history.append(Message(role="assistant", content=assistant_message.text))
    return assistant_message
