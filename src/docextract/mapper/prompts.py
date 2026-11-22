from docextract.llm.types import TextMessage
from docextract.prompts import load_prompt


def map_system_prompt(path: str, version: str, **args: str) -> TextMessage:
    system_message = load_prompt(path, version, **args)
    return TextMessage(role="system", content=system_message)
