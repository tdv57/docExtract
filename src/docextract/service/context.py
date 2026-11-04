"""Gestion de l'historique et du budget de tokens d'une conversation.

Fournit l'estimation du nombre de tokens du contexte et la troncature
de l'historique pour rester sous max_context_tokens.

Un historique est un nombre pair de messages (SytemPrompt, (UserPrompt, AssistantPrompt)*, UserPrompt)
on check si le premier prompt est un SystemPrompt et si le dernier prompt est un UserPromt,
Si le SystemPrompt et le UserPrompt (le dernier) dépassent à eux deux le contexte alors erreur de contexte
On enlève les prompts en commançant par les plus anciens (hors system prompt) et on les enlève deux par deux
on fait une estimation du nombre de token en estimant que 4 char = 1 token + des constantes
"""

from docextract.exceptions import DocExtractError, ErrorCode
from docextract.llm.types import Message
from docextract.service.history import History

REPLY_PRIMING = 3
CHARS_PER_TOKEN = 4
PER_MESSAGE_OVERHEAD = 4


def truncate_history(history: History, user_message: Message) -> tuple[list[Message], int]:
    messages = history.get_messages(user_message)
    _check_errors_in_history(messages)
    if _token_estimate(messages) > history.context_limits.max_context_tokens:
        return _drop_oldest_messages_by_pair(
            messages, history.context_limits.max_context_tokens, history.context_limits.threshold_max_context_tokens
        )
    return (messages, 0)


def _token_estimate_heuristic(message: Message) -> int:
    return len(message["content"]) // CHARS_PER_TOKEN + PER_MESSAGE_OVERHEAD


def _token_estimate(messages: list[Message]) -> int:
    return sum(_token_estimate_heuristic(m) for m in messages) + REPLY_PRIMING


def _drop_oldest_messages_by_pair(
    messages: list[Message], max_context_tokens: int, threshold_max_context_tokens: float
) -> tuple[list[Message], int]:
    system_message, user_message = messages[0], messages[-1]
    if _token_estimate([system_message, user_message]) > max_context_tokens:
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            "Le system prompt et le nouveau user prompt dépassent la fenêtre de contexte autorisée",
        )
    messages_left = messages[1:-1]
    if _token_estimate([system_message, user_message]) > max_context_tokens * threshold_max_context_tokens:
        return ([system_message, user_message], len(messages_left))
    messages_removed = 0
    max_left_context_tokens = (
        max_context_tokens * threshold_max_context_tokens
        - _token_estimate([system_message, user_message])
        + REPLY_PRIMING
    )
    while _token_estimate(messages_left) > max_left_context_tokens:
        messages_left = messages_left[2:]
        messages_removed += 2
    return ([system_message, *messages_left, user_message], messages_removed)


def _check_errors_in_history(messages: list[Message]) -> None:
    if len(messages) % 2 == 1:
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            "Il devrait y avoir un nombre pair de messages",
        )
    if messages[0]["role"] != "system":
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            f"Le premier message n'est pas un system prompt mais un {messages[0]['role']} prompt",
        )
    if messages[-1]["role"] != "user":
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            f"Le dernier message n'est pas un user prompt mais un {messages[-1]['role']} prompt",
        )
