from typing import Any

from pydantic import BaseModel, ConfigDict

from docextract.enums.llm_agent_enum import LlmAgentEnum
from docextract.enums.llm_exchange_end_reason_enum import LlmExchangeEndReasonEnum
from docextract.llm.types import Message, ToolCall


class LlmExchangeModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class LlmExchangeTool(LlmExchangeModel):
    name: str
    description: str
    parameters: dict[str, Any]


class LlmExchangeRequest(LlmExchangeModel):
    model: str
    temperature: float
    messages: list[Message]
    tools: list[LlmExchangeTool]
    tool_choice: str


class LlmExchangeResponse(LlmExchangeModel):
    text: str
    tool_calls: list[ToolCall]


class LlmExchange(LlmExchangeModel):
    id: str
    agent: LlmAgentEnum
    system_prompt_name: str
    end_reason: LlmExchangeEndReasonEnum
    request: LlmExchangeRequest
    response: LlmExchangeResponse
