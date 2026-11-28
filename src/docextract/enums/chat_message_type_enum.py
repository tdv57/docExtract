from enum import StrEnum


class ChatMessageTypeEnum(StrEnum):
    TEXT_DELTA = "text_delta"
    ERROR = "error"
    DONE = "done"
    CONTEXT = "context"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
