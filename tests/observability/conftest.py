from collections.abc import Callable
from datetime import UTC, datetime

import pytest

from docextract.enums.llm_agent_enum import LlmAgentEnum
from docextract.enums.llm_exchange_end_reason_enum import LlmExchangeEndReasonEnum
from docextract.llm.types import TextMessage
from docextract.models.debug_log import LlmExchangeLog
from docextract.models.llm_exchange import LlmExchange, LlmExchangeRequest, LlmExchangeResponse

LOG_CREATED_AT = datetime(2026, 12, 14, 10, 30, tzinfo=UTC)


@pytest.fixture
def make_log() -> Callable[[str], LlmExchangeLog]:
    def _make_log(exchange_id: str) -> LlmExchangeLog:
        return LlmExchangeLog(
            created_at=LOG_CREATED_AT,
            value=LlmExchange(
                id=exchange_id,
                agent=LlmAgentEnum.ASSISTANT,
                system_prompt_name="assistant_emploi/v2",
                end_reason=LlmExchangeEndReasonEnum.COMPLETED,
                request=LlmExchangeRequest(
                    model="mymodel",
                    temperature=0,
                    messages=[TextMessage(role="user", content="Bonjour")],
                    tools=[],
                    tool_choice="auto",
                ),
                response=LlmExchangeResponse(text="Salut", tool_calls=[]),
            ),
        )

    return _make_log
