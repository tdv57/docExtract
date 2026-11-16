from docextract.llm.types import Message
from docextract.prompts import load_prompt


def map_system_prompt(path: str, version: str, **args: str) -> Message:
    system_message = load_prompt(path, version, **args)
    return Message(role="system", content=system_message)
