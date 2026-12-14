from typing import Any

from pydantic import BaseModel, ConfigDict

from docextract.enums.llm_agent_enum import LlmAgentEnum
from docextract.enums.llm_exchange_end_reason_enum import LlmExchangeEndReasonEnum


class LlmExchangeModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class LlmExchangeRequest(LlmExchangeModel):
    model: str
    temperature: float
    messages: list[dict[str, Any]]
    tools: list[dict[str, Any]]
    tool_choice: str | dict[str, Any] | None


class LlmExchangeResponse(LlmExchangeModel):
    text: str
    tool_calls: list[dict[str, Any]]


class LlmExchange(LlmExchangeModel):
    id: str
    agent: LlmAgentEnum
    system_prompt_name: str
    end_reason: LlmExchangeEndReasonEnum
    request: LlmExchangeRequest
    response: LlmExchangeResponse
