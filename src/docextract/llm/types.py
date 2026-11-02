from dataclasses import dataclass
from typing import Literal, TypedDict

from docextract.enums.finish_reason_enum import FinishReasonEnum


class Message(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(frozen=True)
class LlmUsage:
    prompt_tokens: int
    completion_tokens: int
    reasoning_tokens: int | None
    total_tokens: int


@dataclass(frozen=True)
class LlmResponse:
    text: str
    model: str
    finish_reason: FinishReasonEnum | None
    usage: LlmUsage | None
