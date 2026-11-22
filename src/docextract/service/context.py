"""Gestion de l'historique et du budget de tokens d'une conversation.

Fournit l'estimation du nombre de tokens du contexte et la troncature
de l'historique pour rester sous max_context_tokens.

Un historique est un nombre pair de messages (SytemPrompt, (UserPrompt, AssistantPrompt)*, UserPrompt)
on check si le premier prompt est un SystemPrompt et si le dernier prompt est un UserPromt,
Si le SystemPrompt et le UserPrompt (le dernier) dépassent à eux deux le contexte alors erreur de contexte
On enlève les prompts en commançant par les plus anciens (hors system prompt) et on les enlève deux par deux
on fait une estimation du nombre de token en estimant avec tiktoken
"""

from docextract.core import get_tokenizer
from docextract.exceptions import DocExtractError, ErrorCode
from docextract.llm.provider import LlmProvider
from docextract.llm.types import TextMessage
from docextract.models.context import ContextResponse
from docextract.service.history import History
from docextract.service.resume import resume_messages

REPLY_PRIMING = 3
CHARS_PER_TOKEN = 4
PER_MESSAGE_OVERHEAD = 4
PREFIX_RESUME_MESSAGE = "Voici le résumé de nos conversations précédentes:\n"


async def prepare_context(
    history: History, user_message: TextMessage, llm_resume_provider: LlmProvider
) -> ContextResponse:
    _check_errors_in_history(history, user_message)
    (message_to_remove, message_kept, must_resume_resume) = _check_messages_to_remove(history)
    if not must_resume_resume and len(message_to_remove) == 0:
        return ContextResponse(
            messages=prepare_messages(history.get_system_message(), history.get_resume(), user_message, message_kept),
            resume=history.get_resume(),
            message_removed=0,
        )
    try:
        max_tokens = int(history.context_limits.max_context_tokens * History.RESUME_RATIO)
        new_resume = await _get_new_resume(
            must_resume_resume, message_to_remove, history.get_resume(), max_tokens, llm_resume_provider
        )
        return ContextResponse(
            messages=prepare_messages(history.get_system_message(), new_resume, user_message, message_kept),
            resume=new_resume,
            message_removed=len(message_to_remove),
        )
    except DocExtractError:
        new_resume = "" if must_resume_resume else history.get_resume()
        return ContextResponse(
            messages=prepare_messages(history.get_system_message(), new_resume, user_message, message_kept),
            resume=new_resume,
            message_removed=len(message_to_remove),
        )


def prepare_messages(
    system_message: TextMessage, resume: str, user_message: TextMessage, message_kept: list[TextMessage]
) -> list[TextMessage]:
    resume_message = _prepare_resume_message(resume)
    if resume_message is None:
        return [system_message, *message_kept, user_message]
    return [system_message, resume_message, *message_kept, user_message]


async def _get_new_resume(
    must_resume_resume: bool,
    message_to_remove: list[TextMessage],
    resume: str,
    max_tokens: int,
    llm_resume_provider: LlmProvider,
) -> str:
    new_resume = ""
    if must_resume_resume:
        resume_message = _prepare_resume_message(resume)
        if resume_message is not None:
            new_resume = await resume_messages([resume_message, *message_to_remove], max_tokens, llm_resume_provider)
        else:
            new_resume = await resume_messages(message_to_remove, max_tokens, llm_resume_provider)
    else:
        if resume != "":
            new_resume = await resume_messages(message_to_remove, max_tokens, llm_resume_provider)
            new_resume = "\n".join(part for part in (resume, new_resume) if part)
        else:
            new_resume = await resume_messages(message_to_remove, max_tokens, llm_resume_provider)
    return new_resume


def _prepare_resume_message(resume: str) -> TextMessage | None:
    if len(resume) == 0:
        return None
    return TextMessage(role="user", content=(PREFIX_RESUME_MESSAGE + resume))


def _token_estimate_heuristic(message: TextMessage) -> int:
    tokenizer = get_tokenizer()
    return len(tokenizer.encode(message["content"], disallowed_special=())) + PER_MESSAGE_OVERHEAD


def _token_estimate(messages: list[TextMessage]) -> int:
    return sum(_token_estimate_heuristic(m) for m in messages) + REPLY_PRIMING


def _check_messages_to_remove(history: History) -> tuple[list[TextMessage], list[TextMessage], bool]:
    must_resume_resume = False
    resume = history.get_resume()
    context_limits = history.context_limits
    recent_messages = history.get_recent_messages()
    if len(resume) > 0:
        n_resume_tokens = _token_estimate_heuristic(TextMessage(role="user", content=resume))
        if n_resume_tokens > context_limits.max_context_tokens * History.RESUME_RATIO:
            must_resume_resume = True
    if _token_estimate(recent_messages) < context_limits.max_context_tokens * History.RECENT_MESSAGES_RATIO:
        return ([], recent_messages, must_resume_resume)
    message_to_remove = []
    while (
        len(recent_messages) > 0
        and _token_estimate(recent_messages)
        > context_limits.max_context_tokens
        * History.RECENT_MESSAGES_RATIO
        * context_limits.recent_messages_target_ratio
    ):
        message_to_remove.extend(recent_messages[:2])
        recent_messages = recent_messages[2:]
    return (message_to_remove, recent_messages, must_resume_resume)


def _check_errors_in_history(history: History, user_message: TextMessage) -> None:
    history.raise_error()
    if user_message["role"] != "user":
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            f"Le dernier message n'est pas un user prompt mais un {user_message['role']} prompt",
        )
    if (
        _token_estimate([history.get_system_message(), user_message])
        > history.context_limits.max_context_tokens * History.SYSTEM_MESSAGE_AND_USER_MESSAGE_RATIO
    ):
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            "Le system prompt et le nouveau user prompt dépassent la fenêtre de contexte autorisée",
        )
