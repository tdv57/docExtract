import logging
from collections.abc import Sequence
from typing import Any

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.llm.provider import LlmProvider
from docextract.llm.types import AssistantToolCallMessage, Message, ToolCall, ToolMessage
from docextract.models.extract import JobPostingReply, TextReply, ToolErrorReply, ToolOutcome
from docextract.tools.extract_job_posting import EXTRACT_JOB_POSTING_TOOL_DEFINITION, extract_job_posting

logger = logging.getLogger(__name__)


async def extract(messages: Sequence[Message], llm_provider: LlmProvider, max_tool_attempt: int) -> list[ToolOutcome]:
    tools = [EXTRACT_JOB_POSTING_TOOL_DEFINITION]
    tools_map = {EXTRACT_JOB_POSTING_TOOL_DEFINITION.name: extract_job_posting}
    tool_success: list[ToolOutcome] = []
    tool_error: list[ToolErrorReply] = []
    messages_for_extract = list(messages)
    for attempt in range(1, max_tool_attempt + 1):
        assistant_response = await llm_provider.complete(messages_for_extract, tools=tools, tool_choice="auto")
        if not assistant_response.tool_calls:
            return _finalize(tool_success, tool_error, attempt, assistant_response.text)
        tool_error = []
        messages_for_extract.append(
            AssistantToolCallMessage(role="assistant_tool_calls", tool_calls=assistant_response.tool_calls)
        )
        for tool_call in assistant_response.tool_calls:
            tool_outcome, tool_message = _run_tool_call(tool_call, tools_map)
            messages_for_extract.append(tool_message)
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
        if len(tool_error) == 0:
            return _finalize(tool_success, tool_error, attempt, assistant_response.text)
    return _finalize(tool_success, tool_error, max_tool_attempt, "")


def _run_tool_call(tool_call: ToolCall, tools_map: dict[str, Any]) -> tuple[ToolOutcome, ToolMessage]:
    func = tools_map.get(tool_call.name)
    if func is None:
        error_message = "Un tool call avec un nom inconnu a été appelé. Tu dois corriger ce tool call."
        tool_outcome: ToolOutcome = ToolErrorReply(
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
        tool_res = func(tool_call.arguments)
        tool_outcome = JobPostingReply(job_posting=tool_res)
        tool_message = ToolMessage(
            role="tool",
            tool_call_id=tool_call.id,
            content="Ce tool call a réussi, pas la peine de rééxécuter cet outil",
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
    tool_success: list[ToolOutcome], tool_error: list[ToolErrorReply], number_attempt: int, llm_response_text: str
) -> list[ToolOutcome]:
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
    if llm_response_text.strip() != "":
        return [*tool_success, *tool_error, TextReply(type="text", reply=llm_response_text)]
    return [*tool_success, *tool_error]
