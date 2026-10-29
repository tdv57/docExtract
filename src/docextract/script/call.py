from openai import OpenAI
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionMessageParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
)

from docextract.core.config import get_settings

settings = get_settings()
SYSTEM_PROMPT = "Tu es un assistant concis. Réponds en trois phrases maximum."
SYSTEM_PROMPT_EN = "You are a concise assistant. Answer in three sentences maximum."


def print_llm_response(response: ChatCompletion) -> None:

    choice = response.choices[0]
    usage = response.usage

    print(f"Modèle      : {response.model}")
    print(f"Arrêt       : {choice.finish_reason}")
    print(f"Réponse     : {choice.message.content}")
    if usage is not None:
        if usage.completion_tokens_details is not None:
            print(
                f"Tokens      : "
                f"in={usage.prompt_tokens}"
                f"out={usage.completion_tokens}"
                f"reflexion={usage.completion_tokens_details.reasoning_tokens}"
                f"total={usage.total_tokens}"
            )
        else:
            print(f"Tokens      : in={usage.prompt_tokens}out={usage.completion_tokens}total={usage.total_tokens}")


def ask(
    client: OpenAI,
    model: str,
    messages: list[ChatCompletionMessageParam],
    temperature: float,
) -> ChatCompletion:
    return client.chat.completions.create(
        model=model,
        temperature=temperature,
        max_tokens=400,
        messages=messages,
    )


def main() -> None:
    llm_settings = settings.llm
    llm_client = OpenAI(
        api_key=llm_settings.openrouter_api_key.get_secret_value(), base_url=llm_settings.open_ai_base_url
    )

    system_message = ChatCompletionSystemMessageParam(content=SYSTEM_PROMPT, role="system")

    user_prompt = input("Prompt: ").strip()
    if not user_prompt:
        raise SystemExit("Prompt vide.")

    user_message = ChatCompletionUserMessageParam(role="user", content=user_prompt)

    for _ in range(3):
        response = ask(llm_client, llm_settings.model, [system_message, user_message], 0)
        print("Température = 0")
        print_llm_response(response)

        response = ask(llm_client, llm_settings.model, [system_message, user_message], 2)
        print("Température = 2")
        print_llm_response(response)

    response = ask(llm_client, llm_settings.model, [user_message], 0)
    print("Sans SYSTEM PROMPT")
    print_llm_response(response)

    system_message = ChatCompletionSystemMessageParam(content=SYSTEM_PROMPT_EN, role="system")
    user_prompt = input("Prompt anglais: ").strip()
    user_message = ChatCompletionUserMessageParam(role="user", content=user_prompt)

    response = ask(llm_client, llm_settings.model, [user_message], 0)
    print_llm_response(response)


if __name__ == "__main__":
    main()
