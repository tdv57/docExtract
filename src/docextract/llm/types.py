from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal, TypedDict

from pydantic import BaseModel

from docextract.enums.finish_reason_enum import FinishReasonEnum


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


class TextMessage(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


class AssistantToolCallMessage(TypedDict):
    role: Literal["assistant_tool_calls"]
    tool_calls: Sequence[ToolCall]
    content: str


class ToolMessage(TypedDict):
    role: Literal["tool"]
    content: str
    tool_call_id: str


Message = TextMessage | ToolMessage | AssistantToolCallMessage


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


@dataclass(frozen=True)
class ToolCallDeclarationStream:
    tool_call_id: str
    name: str


@dataclass
class ToolCallChunk:
    tool_call_id: str
    name: str
    arguments: str


ToolCallStream = ToolCall


@dataclass(frozen=True)
class TextStreamChunk:
    text: str


LlmStreamResponse = ToolCallDeclarationStream | ToolCallStream | TextStreamChunk
