from enum import StrEnum


class ErrorCode(StrEnum):
    BAD_REQUEST = "bad_request.error"
    LLM_ERROR = "llm_error.error"
    CONTEXT_ERROR = "context_error.error"
    TOOL_CALL_ERROR = "tool_call_error.error"
