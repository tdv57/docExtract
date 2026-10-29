from collections.abc import Iterable

from openai import AsyncOpenAI
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionContentPartTextParam,
    ChatCompletionMessageParam,
    ChatCompletionSystemMessageParam,
)


async def llm_call(
    system_content: Iterable[ChatCompletionContentPartTextParam],
    messages: list[ChatCompletionMessageParam],
    llm_client: AsyncOpenAI,
    llm_model: str,
    temperature: float = 0,
) -> ChatCompletion:

    system_message = ChatCompletionSystemMessageParam(role="system", content=system_content)
    return await llm_client.chat.completions.parse(
        model=llm_model,
        messages=[system_message, *messages],
        temperature=temperature,
    )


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
