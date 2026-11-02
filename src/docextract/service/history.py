from docextract.llm.types import Message

_HISTORY: dict[str, list[Message]] = {}


def get_history(conversation_id: str, system_prompt: Message) -> list[Message]:
    return _HISTORY.setdefault(conversation_id, [system_prompt] if system_prompt is not None else [])
