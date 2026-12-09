import logging
from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import Any

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm import LlmProvider, TextMessage
from docextract.llm.types import Message
from docextract.models import Done, Error
from docextract.models.agent import TextReply, ToolSuccessReply
from docextract.models.chat_event import ChatEventData, ContextEvent
from docextract.service.agent import run_agent_turn, stream_agent_turn
from docextract.service.context import prepare_context
from docextract.service.history import History, get_history
from docextract.tools.tool_registry import TOOL_REGISTRY
from docextract.tools.types import Tool

logger = logging.getLogger(__name__)


async def stream_chat(
    message: TextMessage,
    conversation_id: str,
    llm_provider: LlmProvider,
    llm_resume_provider: LlmProvider,
    system_prompt: TextMessage,
    tools: list[Tool[Any]],
    max_context_tokens: int,
    recent_messages_target_ratio: float,
    summary_target_ratio: float,
    max_agent_iterations: int,
) -> AsyncGenerator[ChatEventData, None]:
    history: History = get_history(
        conversation_id, system_prompt, tools, max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    turn_messages: list[Message] = []
    try:
        context = await prepare_context(history, message, llm_resume_provider)
    except Exception as e:
        if isinstance(e, DocExtractError) and e.error_code in {ErrorCode.LLM_ERROR, ErrorCode.CONTEXT_ERROR}:
            yield Error(message=e.message)
            return
        yield Error(message="Erreur serveur")
        logger.exception("stream_chat: erreur inattendue")
        return
    try:
        if context.message_removed > 0:
            yield ContextEvent(message=f"{context.message_removed} messages ont été enlevé de l'historique")
        async with aclosing(
            stream_agent_turn(
                context.messages, history.get_registry(), llm_provider, max_agent_iterations, turn_messages
            )
        ) as stream:
            async for delta in stream:
                yield delta
    except Exception as e:
        if isinstance(e, DocExtractError) and e.error_code in {ErrorCode.LLM_ERROR, ErrorCode.CONTEXT_ERROR}:
            yield Error(message=e.message)
            return
        yield Error(message="Erreur serveur")
        logger.exception("stream_chat: erreur inattendue")
        return
    finally:
        if len(turn_messages) > 0:
            history.apply_turn(message, turn_messages, context.message_removed, resume=context.resume)
    yield Done()


async def complete_chat(
    message: TextMessage,
    conversation_id: str,
    llm_provider: LlmProvider,
    llm_resume_provider: LlmProvider,
    system_prompt: TextMessage,
    max_context_tokens: int,
    recent_messages_target_ratio: float,
    summary_target_ratio: float,
    max_agent_iterations: int,
) -> list[ToolSuccessReply | TextReply]:
    history: History = get_history(
        conversation_id,
        system_prompt,
        TOOL_REGISTRY,
        max_context_tokens,
        recent_messages_target_ratio,
        summary_target_ratio,
    )
    context = await prepare_context(history, message, llm_resume_provider)
    (tool_outcomes, assistant_messages) = await run_agent_turn(
        context.messages, history.get_registry(), llm_provider, max_agent_iterations
    )
    history.apply_turn(message, assistant_messages, context.message_removed, context.resume)
    return tool_outcomes
