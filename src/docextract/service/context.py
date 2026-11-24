"""Gestion de l'historique et du budget de tokens d'une conversation.

Fournit l'estimation du nombre de tokens du contexte et la troncature
de l'historique pour rester sous max_context_tokens.

Un historique est un nombre pair de messages (SytemPrompt, (UserPrompt, AssistantPrompt)*, UserPrompt)
on check si le premier prompt est un SystemPrompt et si le dernier prompt est un UserPromt,
Si le SystemPrompt et le UserPrompt (le dernier) dépassent à eux deux le contexte alors erreur de contexte
On enlève les prompts en commançant par les plus anciens (hors system prompt) et on les enlève deux par deux
on fait une estimation du nombre de token en estimant avec tiktoken
"""

import json
from collections.abc import Sequence
from dataclasses import asdict
from typing import assert_never

from docextract.core import get_tokenizer
from docextract.exceptions import DocExtractError, ErrorCode
from docextract.llm.provider import LlmProvider
from docextract.llm.types import Message, TextMessage
from docextract.mapper.llm.open_ai import map_tool_definition_to_open_ai_tool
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
    system_message: TextMessage, resume: str, user_message: TextMessage, message_kept: list[Message]
) -> list[Message]:
    resume_message = _prepare_resume_message(resume)
    if resume_message is None:
        return [system_message, *message_kept, user_message]
    return [system_message, resume_message, *message_kept, user_message]


async def _get_new_resume(
    must_resume_resume: bool,
    message_to_remove: list[Message],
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


# Devrait être bougé, dépend d'open_ai
def _token_estimate_heuristic(message: Message) -> int:
    tokenizer = get_tokenizer()
    if (
        message["role"] == "assistant"
        or message["role"] == "user"
        or message["role"] == "system"
        or message["role"] == "tool"
    ):
        return len(tokenizer.encode(message["content"], disallowed_special=())) + PER_MESSAGE_OVERHEAD
    elif message["role"] == "assistant_tool_calls":
        payload = json.dumps([asdict(tc) for tc in message["tool_calls"]], ensure_ascii=False)
        return len(tokenizer.encode(payload, disallowed_special=())) + PER_MESSAGE_OVERHEAD
    else:
        assert_never(message)


def _token_estimate(messages: Sequence[Message]) -> int:
    return sum(_token_estimate_heuristic(m) for m in messages) + REPLY_PRIMING


def _check_messages_to_remove(history: History) -> tuple[list[Message], list[Message], bool]:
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
    message_to_remove: list[Message] = []
    while (
        len(recent_messages) > 0
        and _token_estimate(recent_messages)
        > context_limits.max_context_tokens
        * History.RECENT_MESSAGES_RATIO
        * context_limits.recent_messages_target_ratio
    ):
        new_message_to_remove, recent_messages = _handle_remove(recent_messages)
        message_to_remove.extend(new_message_to_remove)
    return (message_to_remove, recent_messages, must_resume_resume)


def _handle_remove(recent_messages: list[Message]) -> tuple[list[Message], list[Message]]:
    if len(recent_messages) <= 1:
        return (recent_messages, [])
    roles = [message["role"] for message in recent_messages]
    if roles[0] != "user":
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            f"Le message attendu devait être un user prompt mais à la place il y avait un {roles[0]} prompt",
        )
    try:
        next_user_index = roles.index("user", 1)
        return (recent_messages[:next_user_index], recent_messages[next_user_index:])
    except ValueError:
        return (recent_messages, [])


def _check_errors_in_history(history: History, user_message: TextMessage) -> None:
    history.raise_error()
    if user_message["role"] != "user":
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            f"Le dernier message n'est pas un user prompt mais un {user_message['role']} prompt",
        )
    tool_definition_message: TextMessage | None = _tool_to_token_payload(history)
    system_tool_user: list[TextMessage] = (
        [history.get_system_message(), tool_definition_message, user_message]
        if tool_definition_message is not None
        else [history.get_system_message(), user_message]
    )
    if (
        _token_estimate(system_tool_user)
        > history.context_limits.max_context_tokens * History.SYSTEM_MESSAGE_AND_USER_MESSAGE_RATIO
    ):
        raise DocExtractError(
            ErrorCode.CONTEXT_ERROR,
            (
                "Le system prompt, les définitions d'outils et "
                "le nouveau user prompt dépassent la fenêtre de contexte autorisée"
            ),
        )


def _tool_to_token_payload(history: History) -> TextMessage | None:
    if not history.get_registry():
        return None
    payload = json.dumps(
        [map_tool_definition_to_open_ai_tool(tool.tool_definition) for tool in history.get_registry().values()],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return TextMessage(role="system", content=payload)
