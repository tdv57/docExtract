from enum import StrEnum


class ErrorCode(StrEnum):
    BAD_REQUEST = "bad_request.error"
    LLM_ERROR = "llm_error.error"
