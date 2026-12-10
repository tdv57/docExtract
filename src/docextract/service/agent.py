import asyncio
import logging
from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing
from typing import Any, assert_never

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.provider import LlmProvider
from docextract.llm.types import (
    AssistantToolCallMessage,
    Message,
    TextMessage,
    TextStreamChunk,
    ToolCall,
    ToolCallDeclarationStream,
    ToolCallStream,
    ToolMessage,
)
from docextract.models.agent import TextReply, ToolErrorReply, ToolSuccessReply
from docextract.models.chat_event import (
    ChatEventData,
    TextDelta,
    ToolCallEvent,
    ToolIdentifier,
    ToolResultErrorEvent,
    ToolResultEvent,
    ToolResultSuccessEvent,
)
from docextract.tools.types import Tool

logger = logging.getLogger(__name__)


async def run_agent_turn(
    messages: Sequence[Message],
    tool_registry: dict[str, Tool[Any]],
    llm_provider: LlmProvider,
    max_agent_iterations: int,
) -> tuple[list[ToolSuccessReply | TextReply], list[Message]]:
    tools = [tool.tool_definition for tool in tool_registry.values()]
    tool_success: list[ToolSuccessReply] = []
    tool_error: list[ToolErrorReply] = []
    new_messages: list[Message] = []
    for attempt in range(1, max_agent_iterations):
        assistant_response = await llm_provider.complete([*messages, *new_messages], tools=tools, tool_choice="auto")
        if not assistant_response.tool_calls:
            return _finalize(tool_success, tool_error, attempt, new_messages, assistant_response.text)
        tool_error = []
        new_messages.append(
            AssistantToolCallMessage(
                role="assistant_tool_calls", tool_calls=assistant_response.tool_calls, content=assistant_response.text
            )
        )
        for tool_call in assistant_response.tool_calls:
            tool_outcome, tool_message = _run_tool_call(tool_call, tool_registry)
            new_messages.append(tool_message)
            if tool_outcome in tool_success:
                logger.warning(
                    "ToolCalling already called, tool_call_id: %s tool_call_name: %s attempt number: %d",
                    tool_call.id,
                    tool_call.name,
                    attempt,
                )
                continue
            if isinstance(tool_outcome, ToolErrorReply):
                tool_error.append(tool_outcome)
            else:
                tool_success.append(tool_outcome)
    assistant_response = await llm_provider.complete([*messages, *new_messages], tools=tools, tool_choice="none")
    return _finalize(tool_success, tool_error, max_agent_iterations, new_messages, assistant_response.text)


async def stream_agent_turn(
    messages: Sequence[Message],
    tool_registry: dict[str, Tool[Any]],
    llm_provider: LlmProvider,
    max_agent_iterations: int,
    turn_messages: list[Message],
) -> AsyncGenerator[ChatEventData, None]:
    tools = [tool.tool_definition for tool in tool_registry.values()]
    tool_errors: list[ToolErrorReply] = []
    tool_success: list[ToolSuccessReply] = []
    for attempt in range(1, max_agent_iterations):
        tool_calls: dict[str, ToolCall] = {}
        tool_messages: dict[str, ToolMessage] = {}
        text = ""
        assistant_tool_call_messages = None
        tool_errors = []
        try:
            async with aclosing(
                llm_provider.stream([*messages, *turn_messages], tools=tools, tool_choice="auto")
            ) as stream:
                async for delta in stream:
                    if isinstance(delta, TextStreamChunk):
                        text += delta.text
                        yield TextDelta(text=delta.text)
                    elif isinstance(delta, ToolCallDeclarationStream):
                        if _is_known_tool(delta.name, tool_registry):
                            yield ToolCallEvent(tool_calls=[ToolIdentifier(id=delta.tool_call_id, name=delta.name)])
                    elif isinstance(delta, ToolCallStream):
                        tool_calls[delta.id] = delta
                    else:
                        assert_never(delta)
                if tool_calls:
                    assistant_tool_call_messages = AssistantToolCallMessage(
                        role="assistant_tool_calls",
                        tool_calls=list(tool_calls.values()),
                        content=text,
                    )
            async for tool_outcome in _handle_async_tool_calls(
                tool_calls, tool_messages, tool_registry, tool_errors, tool_success
            ):
                yield tool_outcome
        except (asyncio.CancelledError, GeneratorExit):
            _handle_sse_interruption(text, assistant_tool_call_messages, tool_calls, tool_messages)
            raise
        finally:
            if assistant_tool_call_messages is not None:
                turn_messages.extend(
                    [
                        assistant_tool_call_messages,
                        *[tool_message for tool_message in tool_messages.values()],
                    ]
                )
            else:
                _finalize_stream(tool_success, tool_errors, attempt, text, turn_messages)
        if assistant_tool_call_messages is None:
            _raise_if_result_wrong(text, tool_errors, tool_success)
            return
    text = ""
    try:
        async with aclosing(
            llm_provider.stream([*messages, *turn_messages], tools=tools, tool_choice="none")
        ) as stream:
            async for delta in stream:
                if isinstance(delta, TextStreamChunk):
                    text += delta.text
                    yield TextDelta(text=delta.text)
    finally:
        _finalize_stream(tool_success, tool_errors, max_agent_iterations, text, turn_messages)
    _raise_if_result_wrong(text, tool_errors, tool_success)
    return


def _raise_if_result_wrong(text: str, tool_errors: list[ToolErrorReply], tool_success: list[ToolSuccessReply]) -> None:
    if text.strip() == "" and (len(tool_errors) > 0 or len(tool_success) == 0):
        raise DocExtractError(ErrorCode.LLM_ERROR, "Une erreur est intervenue lors de la réponse de l'assistant")


def _is_known_tool(tool_name: str, tool_registry: dict[str, Tool[Any]]) -> bool:
    return tool_name in tool_registry


def _run_tool_call(
    tool_call: ToolCall, tool_registry: dict[str, Tool[Any]]
) -> tuple[ToolSuccessReply | ToolErrorReply, ToolMessage]:
    if not _is_known_tool(tool_call.name, tool_registry):
        error_message = "Un tool call avec un nom inconnu a été appelé. Tu dois corriger ce tool call."
        tool_outcome: ToolSuccessReply | ToolErrorReply = ToolErrorReply(
            llm_error=error_message,
            user_error="Une erreur est survenue lors du traitement de votre demande. Veuillez réessayer.",
            tool_call_id=tool_call.id,
            tool_call_name=tool_call.name,
        )
        tool_message = ToolMessage(
            role="tool",
            tool_call_id=tool_call.id,
            content=f"Ce tool call c'est mal passé\ntool_call_name:{tool_call.name}\nError: {error_message}",
        )
        logger.warning(
            "Tool call failed tool_call_id: %s tool_call_name: %s error: %s",
            tool_call.id,
            tool_call.name,
            error_message,
        )
        return tool_outcome, tool_message
    tool = tool_registry[tool_call.name]
    try:
        func = tool.func
        tool_res = func(tool_call.arguments)
        tool_outcome = tool.tool_reply(content=tool_res)
        tool_message = ToolMessage(
            role="tool",
            tool_call_id=tool_call.id,
            content=f"Ce tool call a réussi, pas la peine de rééxécuter cet outil, {tool_outcome.model_dump_json()}",
        )
        return tool_outcome, tool_message
    except DocExtractError as e:
        error_message = (
            f"Un tool call a échoué avec le message d'erreur suivant: {e.message}. Tu dois corriger ce tool call."
        )
        tool_outcome = ToolErrorReply(
            llm_error=error_message,
            user_error="Une erreur est survenue lors du traitement de votre demande. Veuillez réessayer.",
            tool_call_id=tool_call.id,
            tool_call_name=tool_call.name,
        )
        tool_message = ToolMessage(
            role="tool", tool_call_id=tool_call.id, content=f"Ce tool call c'est mal passé\nError: {error_message}"
        )
        logger.warning(
            "Tool call failed tool_call_id: %s tool_call_name: %s error: %s",
            tool_call.id,
            tool_call.name,
            error_message,
        )
        return tool_outcome, tool_message
    except Exception as e:
        detail = str(e) or "(aucun message)"
        if len(detail) > 100:
            detail = detail[:100] + "... [tronqué]"

        error_message = (
            f"L'exécution du tool '{tool_call.name}' a échoué.\n"
            f"Type d'erreur : {type(e).__name__}\n"
            f"Message : {detail}\n"
            "La cause peut venir des arguments ou être extérieure à l'appel. "
            "Si les arguments sont en cause, corrige-les. "
            "Si l'erreur semble temporaire, tu peux réessayer une fois. "
            "Sinon, ne répète pas le même appel : essaie une autre approche "
            "ou explique le problème à l'utilisateur."
        )
        tool_outcome = ToolErrorReply(
            llm_error=error_message,
            user_error="Une erreur est survenue lors du traitement de votre demande. Veuillez réessayer.",
            tool_call_id=tool_call.id,
            tool_call_name=tool_call.name,
        )
        tool_message = ToolMessage(
            role="tool", tool_call_id=tool_call.id, content=f"Ce tool call c'est mal passé\nError: {error_message}"
        )
        logger.warning(
            "Tool call failed tool_call_id: %s tool_call_name: %s error: %s",
            tool_call.id,
            tool_call.name,
            error_message,
        )
        return tool_outcome, tool_message


def _finalize(
    tool_success: list[ToolSuccessReply],
    tool_errors: list[ToolErrorReply],
    number_attempt: int,
    messages_for_turn: list[Message],
    llm_response_text: str,
) -> tuple[list[ToolSuccessReply | TextReply], list[Message]]:
    if len(tool_errors) > 0:
        details = "\n".join(
            f"tool_call_id={e.tool_call_id} name={e.tool_call_name} error={e.llm_error}" for e in tool_errors
        )
        logger.error(
            "Tool calls ended with error: %d error(s) after %d attempt(s)%s",
            len(tool_errors),
            number_attempt,
            details,
        )
    else:
        logger.info(
            "Agent turn finished after %d tool call round(s) and %d tool outcome(s)",
            number_attempt - 1,
            len(tool_success),
        )
    _raise_if_result_wrong(llm_response_text, tool_errors, tool_success)
    replies: list[ToolSuccessReply | TextReply] = [*tool_success]
    if llm_response_text.strip() != "":
        messages_for_turn.append(TextMessage(role="assistant", content=llm_response_text))
        replies.append(TextReply(reply=llm_response_text))
    return (replies, messages_for_turn)


def _finalize_stream(
    tool_success: list[ToolSuccessReply],
    tool_error: list[ToolErrorReply],
    number_attempt: int,
    llm_response_text: str,
    turn_messages: list[Message],
) -> None:
    if len(tool_error) > 0:
        details = "\n".join(
            f"tool_call_id={e.tool_call_id} name={e.tool_call_name} error={e.llm_error}" for e in tool_error
        )
        logger.error(
            "Tool calls ended with error: %d error(s) after %d attempt(s)%s",
            len(tool_error),
            number_attempt,
            details,
        )
    else:
        logger.info(
            "Agent turn finished after %d tool call round(s) and %d tool outcome(s)",
            number_attempt - 1,
            len(tool_success),
        )
    if llm_response_text.strip() != "":
        turn_messages.append(TextMessage(role="assistant", content=llm_response_text))


async def _handle_async_tool_calls(
    tool_calls: dict[str, ToolCall],
    tool_messages: dict[str, ToolMessage],
    tool_registry: dict[str, Tool[Any]],
    tool_errors: list[ToolErrorReply],
    tool_success: list[ToolSuccessReply],
) -> AsyncGenerator[ChatEventData, None]:
    for tool_call in tool_calls.values():
        (tool_outcome, tool_message) = _run_tool_call(tool_call, tool_registry)
        if isinstance(tool_outcome, ToolErrorReply):
            tool_errors.append(tool_outcome)
        else:
            tool_success.append(tool_outcome)
        tool_messages[tool_call.id] = tool_message
        if _is_known_tool(tool_call.name, tool_registry):
            yield _process_tool_outcome_to_event(tool_outcome, tool_call)


def _process_tool_outcome_to_event(
    tool_outcome: ToolErrorReply | ToolSuccessReply, tool_call: ToolCall
) -> ToolResultEvent:
    if isinstance(tool_outcome, ToolErrorReply):
        return ToolResultErrorEvent(
            tool_identifier=ToolIdentifier(id=tool_call.id, name=tool_call.name), message=tool_outcome.user_error
        )
    else:
        return ToolResultSuccessEvent(
            tool_identifier=ToolIdentifier(id=tool_call.id, name=tool_call.name), tool_reply=tool_outcome
        )


def _handle_sse_interruption(
    text: str,
    assistant_tool_call_messages: AssistantToolCallMessage | None,
    tool_calls: dict[str, ToolCallStream],
    tool_messages: dict[str, ToolMessage],
) -> None:
    if assistant_tool_call_messages is not None:
        assistant_tool_call_messages["content"] = text
        for tool_call_id in tool_calls:
            if tool_messages.get(tool_call_id) is None:
                tool_messages[tool_call_id] = ToolMessage(
                    role="tool",
                    tool_call_id=tool_call_id,
                    content="Résultat indisponible : l'utilisateur a interrompu la réponse.",
                )
