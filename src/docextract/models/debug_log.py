from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict

from docextract.enums.debug_event_enum import DebugEventEnum
from docextract.models.llm_exchange import LlmExchange


class DebugLogBase[ValueT: BaseModel](BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, json_schema_serialization_defaults_required=True)

    created_at: AwareDatetime
    value: ValueT


class LlmExchangeLog(DebugLogBase[LlmExchange]):
    event: Literal[DebugEventEnum.LLM_EXCHANGE] = DebugEventEnum.LLM_EXCHANGE
