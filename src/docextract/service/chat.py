from collections.abc import AsyncGenerator

from fastapi.sse import ServerSentEvent
from openai import AsyncOpenAI
from openai.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
)

from docextract.service.history import get_history
from docextract.service.llm import llm_stream


async def stream_chat (
    message: ChatCompletionUserMessageParam,
    conversation_id: str,
    llm_client: AsyncOpenAI,
    llm_model: str,
    system_prompt: ChatCompletionSystemMessageParam) -> AsyncGenerator[ServerSentEvent, None]:
    history: list[ChatCompletionMessageParam] = get_history(conversation_id, system_prompt)
    async for event in llm_stream(history=history, user_message=message, llm_client=llm_client, llm_model=llm_model):
        yield event

