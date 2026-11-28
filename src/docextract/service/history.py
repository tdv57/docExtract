"""
La fenêtre contexte se partage ainsi:
    - 20 % system prompt + le dernier user prompt
    - le résumé prend 20% également
    - la réponse de l'assistant (à prévoir) prend 10%
    - le reste pour les messages récents

On met en place deux taux:
    - recent_messages_target_ratio: quand on enlève des messages
        il faut être en terme de token en dessous de ce
        ratio * le nombre de token maximum pour les messages récents
    - summary_target_ratio: quand on enlève des messages du résumé
        il faut être en terme de token en dessous de ce
        ratio * le nombre de token maximum pour le résumé
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Self

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import Message, TextMessage
from docextract.tools.types import Tool


@dataclass(frozen=True)
class ContextLimits:
    max_context_tokens: int
    recent_messages_target_ratio: float
    summary_target_ratio: float


class History:
    SYSTEM_MESSAGE_AND_USER_MESSAGE_RATIO = 0.2
    ASSISTANT_MESSAGE_RATIO = 0.1
    RESUME_RATIO = 0.2
    RECENT_MESSAGES_RATIO = 0.5

    def __init__(
        self,
        conversation_id: str,
        system_prompt: TextMessage,
        tools: list[Tool[Any]],
        max_context_tokens: int,
        recent_messages_target_ratio: float,
        summary_target_ratio: float,
    ) -> None:
        self.conversation_id: str = conversation_id
        self._system_message: TextMessage = system_prompt
        self._index: int = 0
        self._history: list[Message] = []
        self._resume: str = ""
        self.context_limits: ContextLimits = ContextLimits(
            max_context_tokens, recent_messages_target_ratio, summary_target_ratio
        )
        self._registry: dict[str, Tool[Any]] = {tool.tool_definition.name: tool for tool in tools}

    def get_resume(self) -> str:
        if len(self._resume) == 0:
            return ""
        return self._resume

    def get_registry(self) -> dict[str, Tool[Any]]:
        return self._registry

    def get_system_message(self) -> TextMessage:
        return self._system_message

    def apply_round(
        self, user_message: TextMessage, assistant_message: TextMessage, n_message_removed: int, resume: str
    ) -> Self:
        self._history.extend([user_message, assistant_message])
        self._index += n_message_removed
        self._resume = resume
        return self

    def apply_turn(
        self,
        user_message: TextMessage,
        assistant_messages: Sequence[Message],
        n_message_removed: int,
        resume: str,
    ) -> Self:
        self._history.extend([user_message, *assistant_messages])
        self._index += n_message_removed
        self._resume = resume
        return self

    def get_recent_messages(self) -> list[Message]:
        return self._history[self._index :]

    def raise_error(self) -> None:
        if self._system_message["role"] != "system":
            raise DocExtractError(
                ErrorCode.CONTEXT_ERROR,
                f"Le premier message n'est pas un system prompt mais un {self._system_message['role']} prompt",
            )

    def __eq__(self, other: object) -> bool:
        if isinstance(other, History):
            return (self.conversation_id, self._history, self._index) == (
                other.conversation_id,
                other._history,
                other._index,
            )
        return False

    def __repr__(self) -> str:
        fields = ", ".join(f"{k}={v!r}" for k, v in vars(self).items())
        return f"{type(self).__name__}({fields})"


_HISTORY: dict[str, History] = {}


def get_history(
    conversation_id: str,
    system_prompt: TextMessage,
    tools: list[Tool[Any]],
    max_context_tokens: int,
    recent_messages_target_ratio: float,
    summary_target_ratio: float,
) -> History:
    if conversation_id not in _HISTORY:
        _HISTORY[conversation_id] = History(
            conversation_id,
            system_prompt,
            tools,
            max_context_tokens,
            recent_messages_target_ratio,
            summary_target_ratio,
        )
    return _HISTORY[conversation_id]


def delete_history(conversation_id: str) -> None:
    _HISTORY.pop(conversation_id, None)
