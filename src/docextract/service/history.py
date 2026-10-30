from openai.types.chat import ChatCompletionMessageParam, ChatCompletionSystemMessageParam

_HISTORY: dict[str, list[ChatCompletionMessageParam]] = {}

def get_history(
    conversation_id: str,
    system_prompt: ChatCompletionSystemMessageParam | None
    ) -> list[ChatCompletionMessageParam]:
    return _HISTORY.setdefault(conversation_id, [system_prompt] if system_prompt is not None else [])
