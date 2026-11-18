from dataclasses import dataclass, field
from typing import Literal, Self, TypedDict

from pydantic import BaseModel, model_validator

from docextract.enums.finish_reason_enum import FinishReasonEnum


class Message(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str

@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str 
    arguments: str
    
@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str 
    parameters: type[BaseModel]

ToolChoice = Literal["auto", "none", "required"] | ToolDefinition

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
    tool_calls: list[ToolCall] = field(default_factory=list)