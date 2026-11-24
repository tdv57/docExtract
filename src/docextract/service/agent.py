import logging
from collections.abc import Sequence
from typing import Any

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.provider import LlmProvider
from docextract.llm.types import AssistantToolCallMessage, Message, TextMessage, ToolCall, ToolMessage
from docextract.models.agent import TextReply, ToolErrorReply, ToolSuccessReply
from docextract.tools.types import Tool

logger = logging.getLogger(__name__)


async def run_agent_turn(
    messages: Sequence[Message],
    tool_registry: dict[str, Tool[Any]],
    llm_provider: LlmProvider,
    max_agent_iterations: int,
) -> tuple[list[ToolSuccessReply[Any] | TextReply], list[Message]]:
    tools = [tool.tool_definition for tool in tool_registry.values()]
    tool_success: list[ToolSuccessReply[Any]] = []
    tool_error: list[ToolErrorReply] = []
    new_messages: list[Message] = []
    for attempt in range(1, max_agent_iterations):
        assistant_response = await llm_provider.complete([*messages, *new_messages], tools=tools, tool_choice="auto")
        if not assistant_response.tool_calls:
            return _finalize(tool_success, tool_error, attempt, new_messages, assistant_response.text)
        tool_error = []
        new_messages.append(
            AssistantToolCallMessage(role="assistant_tool_calls", tool_calls=assistant_response.tool_calls)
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


def _run_tool_call(
    tool_call: ToolCall, tool_registry: dict[str, Tool[Any]]
) -> tuple[ToolSuccessReply[Any] | ToolErrorReply, ToolMessage]:
    tool = tool_registry.get(tool_call.name)
    if tool is None:
        error_message = "Un tool call avec un nom inconnu a été appelé. Tu dois corriger ce tool call."
        tool_outcome: ToolSuccessReply[Any] | ToolErrorReply = ToolErrorReply(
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


def _finalize(
    tool_success: list[ToolSuccessReply[Any]],
    tool_error: list[ToolErrorReply],
    number_attempt: int,
    messages_for_turn: list[Message],
    llm_response_text: str,
) -> tuple[list[ToolSuccessReply[Any] | TextReply], list[Message]]:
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
        logger.info("Tool calls succeeded after %d attempts and %d tool outcomes", number_attempt, len(tool_success))
    if llm_response_text.strip() == "" and (len(tool_error) > 0 or len(tool_success) == 0):
        raise DocExtractError(ErrorCode.LLM_ERROR, "Une erreur est intervenue lors de la réponse de l'assistant")
    replies: list[ToolSuccessReply[Any] | TextReply] = [*tool_success]
    if llm_response_text.strip() != "":
        messages_for_turn.append(TextMessage(role="assistant", content=llm_response_text))
        replies.append(TextReply(reply=llm_response_text))
    return (replies, messages_for_turn)
