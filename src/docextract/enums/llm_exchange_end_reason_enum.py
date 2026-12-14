from enum import StrEnum


class LlmExchangeEndReasonEnum(StrEnum):
    COMPLETED = "completed"
    FAILED = "failed"
    INTERRUPTED = "interrupted"
