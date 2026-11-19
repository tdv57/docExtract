from collections.abc import Sequence

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.provider import LlmProvider
from docextract.llm.types import Message
from docextract.models.extract import JobPostingReply, TextReply, ToolOutcome
from docextract.tools.extract_job_posting import EXTRACT_JOB_POSTING_TOOL_DEFINITION, extract_job_posting


async def extract(messages: Sequence[Message], llm_provider: LlmProvider) -> list[ToolOutcome]:
    tools = [EXTRACT_JOB_POSTING_TOOL_DEFINITION]
    tools_map = {EXTRACT_JOB_POSTING_TOOL_DEFINITION.name: extract_job_posting}
    assistant_response = await llm_provider.complete(messages, tools=tools, tool_choice="auto")
    tool_outcomes: list[ToolOutcome] = []
    if not assistant_response.tool_calls:
        return [TextReply(reply=assistant_response.text)]
    for tool_call in assistant_response.tool_calls:
        try:
            func = tools_map[tool_call.name]
        except KeyError as e:
            raise DocExtractError(
                ErrorCode.TOOL_CALL_ERROR, f"Un toolcall avec un nom inconnu a été appelé {tool_call.name}"
            ) from e
        try:
            tool_res = func(tool_call.arguments)
            tool_outcomes.append(JobPostingReply(job_posting=tool_res))
        except DocExtractError as e:
            raise DocExtractError(
                ErrorCode.TOOL_CALL_ERROR,
                f"ToolCall: {tool_call.name} avec l'id {tool_call.id} a échoué avec le message suivant: {e.message}",
            ) from e

    if assistant_response.text.strip() != "":
        tool_outcomes.append(TextReply(reply=assistant_response.text))
    return tool_outcomes
