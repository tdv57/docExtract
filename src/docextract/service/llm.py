from collections.abc import AsyncGenerator

from fastapi.sse import ServerSentEvent
from openai import AsyncOpenAI, OpenAIError
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionAssistantMessageParam,
    ChatCompletionMessageParam,
    ChatCompletionUserMessageParam,
)

from docextract.api.schemas.chat import Done, Error, TextDelta
from docextract.enums.sse_event_enum import SseEventEnum


async def llm_call(
    messages: list[ChatCompletionMessageParam],
    llm_client: AsyncOpenAI,
    llm_model: str,
    temperature: float = 0,
) -> ChatCompletion:
    return await llm_client.chat.completions.parse(
        model=llm_model,
        messages=messages,
        temperature=temperature,
    )

async def llm_stream(
    history: list[ChatCompletionMessageParam],
    user_message: ChatCompletionUserMessageParam,
    llm_client: AsyncOpenAI,
    llm_model: str,
    temperature: float = 0,
) -> AsyncGenerator[ServerSentEvent, None]:
    messages = [*history, user_message]
    assistant_text = ""
    try:
        chunks = await llm_client.chat.completions.create(
            model=llm_model,
            messages=messages,
            temperature=temperature,
            stream=True
        )
        async for chunk in chunks:
            if chunk.choices and (delta := chunk.choices[0].delta.content):
                assistant_text += delta
                yield ServerSentEvent(event=SseEventEnum.CHAT, data=TextDelta(text=delta))
    except OpenAIError as e:
        yield ServerSentEvent(event=SseEventEnum.CHAT, data=Error(message=str(e)))
        return

    history.append(user_message)
    history.append(ChatCompletionAssistantMessageParam(role="assistant",content=assistant_text))
    yield ServerSentEvent(event=SseEventEnum.CHAT, data=Done())


def print_chat_completion(chat_completion: ChatCompletion) -> None:
    choice = chat_completion.choices[0]
    usage = chat_completion.usage

    print(f"Modèle      : {chat_completion.model}")
    print(f"Arrêt       : {choice.finish_reason}")
    print(f"Réponse     : {choice.message.content}")
    if usage is not None:
        if usage.completion_tokens_details is not None:
            print(
                f"Tokens      : "
                f"\nin={usage.prompt_tokens}"
                f"\nout={usage.completion_tokens}"
                f"\nreflexion={usage.completion_tokens_details.reasoning_tokens}"
                f"\ntotal={usage.total_tokens}"
            )
        else:
            print(
                f"Tokens      : \nin={usage.prompt_tokens}\nout={usage.completion_tokens}\ntotal={usage.total_tokens}"
            )
