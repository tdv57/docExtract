from openai.types.chat import ChatCompletionContentPartTextParam, ChatCompletionSystemMessageParam

from docextract.prompts import load_prompt


def map_system_prompt(path: str, version: str, **args: str) -> ChatCompletionSystemMessageParam:
    system_message = load_prompt("assistant_emploi", "v1")
    system_content: ChatCompletionContentPartTextParam = \
        ChatCompletionContentPartTextParam(type="text", text=system_message)
    return ChatCompletionSystemMessageParam(role="system", content=[system_content])
