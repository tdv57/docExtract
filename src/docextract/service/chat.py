from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import Any

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm import LlmProvider, TextMessage
from docextract.models import Done, Error, TextDelta
from docextract.models.agent import TextReply, ToolSuccessReply
from docextract.models.chat_event import ChatEventData, ContextEvent
from docextract.service.agent import run_agent_turn
from docextract.service.context import prepare_context
from docextract.service.history import History, get_history
from docextract.tools.tool_registry import TOOL_REGISTRY


async def stream_chat(
    message: TextMessage,
    conversation_id: str,
    llm_provider: LlmProvider,
    llm_resume_provider: LlmProvider,
    system_prompt: TextMessage,
    max_context_tokens: int,
    recent_messages_target_ratio: float,
    summary_target_ratio: float,
) -> AsyncGenerator[ChatEventData, None]:

    assistant_text = ""
    history: History = get_history(
        conversation_id, system_prompt, [], max_context_tokens, recent_messages_target_ratio, summary_target_ratio
    )
    n_message_removed_finally = 0
    try:
        context = await prepare_context(history, message, llm_resume_provider)
        n_message_removed_finally = context.message_removed
        if context.message_removed > 0:
            yield ContextEvent(message=f"{context.message_removed} messages ont été enlevé de l'historique")
        async with aclosing(llm_provider.stream(context.messages)) as stream:
            async for delta in stream:
                assistant_text += delta
                yield TextDelta(text=delta)
    except DocExtractError as e:
        if e.error_code not in {ErrorCode.LLM_ERROR, ErrorCode.CONTEXT_ERROR}:
            raise
        yield Error(message=e.message)
        return
    finally:
        if assistant_text != "":
            history.apply_round(
                user_message=message,
                assistant_message=TextMessage(role="assistant", content=assistant_text),
                n_message_removed=n_message_removed_finally,
                resume=context.resume,
            )
            for m in context.messages:
                print(m)
                print("\n\n")
            print(TextMessage(role="assistant", content=assistant_text))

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
) -> list[ToolSuccessReply[Any] | TextReply]:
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
