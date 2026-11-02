from docextract.llm.types import Message
from docextract.prompts import load_prompt


def map_system_prompt(path: str, version: str, **args: str) -> Message:
    system_message = load_prompt("assistant_emploi", "v1")
    return Message(role="system", content=system_message)
