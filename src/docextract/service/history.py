from dataclasses import dataclass
from typing import Self

from docextract.llm.types import Message


@dataclass(frozen=True)
class ContextLimits:
    max_context_tokens: int
    threshold_max_context_tokens: float


class History:
    def __init__(
        self, conversation_id: str, system_prompt: Message, max_context_tokens: int, threshold_max_context_tokens: float
    ) -> None:
        self.conversation_id: str = conversation_id
        self._system_prompt: Message = system_prompt
        self._index: int = 0
        self._history: list[Message] = []
        self.context_limits: ContextLimits = ContextLimits(max_context_tokens, threshold_max_context_tokens)

    def get_messages(self, user_message: Message) -> list[Message]:
        return [self._system_prompt, *self._history[self._index :], user_message]

    def apply_round(self, user_message: Message, assistant_message: Message, n_message_removed: int) -> Self:
        self._history.extend([user_message, assistant_message])
        self._index += n_message_removed
        return self

    def __eq__(self, other: object) -> bool:
        if isinstance(other, History):
            return (self.conversation_id, self._history, self._index) == (
                other.conversation_id,
                other._history,
                other._index,
            )
        return False


_HISTORY: dict[str, History] = {}


def get_history(
    conversation_id: str, system_prompt: Message, max_context_tokens: int, threshold_max_context_tokens: float
) -> History:
    if conversation_id not in _HISTORY:
        _HISTORY[conversation_id] = History(
            conversation_id, system_prompt, max_context_tokens, threshold_max_context_tokens
        )
    return _HISTORY[conversation_id]


def delete_history(conversation_id: str) -> None:
    _HISTORY.pop(conversation_id, None)
