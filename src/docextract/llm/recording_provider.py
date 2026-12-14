import logging
from collections.abc import AsyncGenerator, Sequence
from contextlib import aclosing
from dataclasses import dataclass
from uuid import uuid4

from docextract.enums.llm_agent_enum import LlmAgentEnum
from docextract.enums.llm_exchange_end_reason_enum import LlmExchangeEndReasonEnum
from docextract.llm.provider import LlmProvider
from docextract.llm.types import (
    LlmResponse,
    LlmStreamResponse,
    Message,
    TextStreamChunk,
    ToolCall,
    ToolChoice,
    ToolDefinition,
)
from docextract.models.debug_log import LlmExchangeLog
from docextract.models.llm_exchange import LlmExchange, LlmExchangeRequest, LlmExchangeResponse, LlmExchangeTool
from docextract.observability.clock import Clock, utc_now
from docextract.observability.conversation_journal import ConversationJournal

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RecordingContext:
    conversation_id: str
    agent: LlmAgentEnum
    system_prompt_name: str
    model: str


class RecordingProvider(LlmProvider):
    def __init__(
        self,
        inner: LlmProvider,
        context: RecordingContext,
        journal: ConversationJournal,
        clock: Clock = utc_now,
    ) -> None:
        self._inner = inner
        self._context = context
        self._journal = journal
        self._clock = clock

    async def stream(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> AsyncGenerator[LlmStreamResponse, None]:
        request = self._build_request(messages, temperature, tools, tool_choice)
        end_reason = LlmExchangeEndReasonEnum.INTERRUPTED
        text = ""
        tool_calls: list[ToolCall] = []
        try:
            async with aclosing(
                self._inner.stream(messages, temperature=temperature, tools=tools, tool_choice=tool_choice)
            ) as stream:
                async for delta in stream:
                    if isinstance(delta, TextStreamChunk):
                        text += delta.text
                    elif isinstance(delta, ToolCall):
                        tool_calls.append(delta)
                    yield delta
            end_reason = LlmExchangeEndReasonEnum.COMPLETED
        except Exception:
            end_reason = LlmExchangeEndReasonEnum.FAILED
            raise
        finally:
            self._record(request, end_reason, text, tool_calls)

    async def complete(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> LlmResponse:
        request = self._build_request(messages, temperature, tools, tool_choice)
        end_reason = LlmExchangeEndReasonEnum.INTERRUPTED
        text = ""
        tool_calls: list[ToolCall] = []
        try:
            response = await self._inner.complete(
                messages, temperature=temperature, tools=tools, tool_choice=tool_choice
            )
            text = response.text
            tool_calls = response.tool_calls
            end_reason = LlmExchangeEndReasonEnum.COMPLETED
            return response
        except Exception:
            end_reason = LlmExchangeEndReasonEnum.FAILED
            raise
        finally:
            self._record(request, end_reason, text, tool_calls)

    async def aclose(self) -> None:
        await self._inner.aclose()

    def _build_request(
        self,
        messages: Sequence[Message],
        temperature: float,
        tools: Sequence[ToolDefinition],
        tool_choice: ToolChoice,
    ) -> LlmExchangeRequest | None:
        try:
            return LlmExchangeRequest(
                model=self._context.model,
                temperature=temperature,
                messages=list(messages),
                tools=[
                    LlmExchangeTool(
                        name=tool.name, description=tool.description, parameters=tool.parameters.model_json_schema()
                    )
                    for tool in tools
                ],
                tool_choice=tool_choice.name if isinstance(tool_choice, ToolDefinition) else tool_choice,
            )
        except Exception:
            self._warn_not_recorded()
            return None

    def _record(
        self,
        request: LlmExchangeRequest | None,
        end_reason: LlmExchangeEndReasonEnum,
        text: str,
        tool_calls: list[ToolCall],
    ) -> None:
        if request is None:
            return
        try:
            self._write_log(request, end_reason, text, tool_calls)
        except Exception:
            self._warn_not_recorded()

    def _warn_not_recorded(self) -> None:
        logger.warning(
            "LLM exchange not fully recorded conversation=%s agent=%s",
            self._context.conversation_id,
            self._context.agent,
            exc_info=True,
        )

    def _write_log(
        self,
        request: LlmExchangeRequest,
        end_reason: LlmExchangeEndReasonEnum,
        text: str,
        tool_calls: list[ToolCall],
    ) -> None:
        log = LlmExchangeLog(
            created_at=self._clock(),
            value=LlmExchange(
                id=str(uuid4()),
                agent=self._context.agent,
                system_prompt_name=self._context.system_prompt_name,
                end_reason=end_reason,
                request=request,
                response=LlmExchangeResponse(text=text, tool_calls=tool_calls),
            ),
        )
        self._journal.add(log)
        logger.info(
            "%s conversation=%s exchange=%s agent=%s prompt=%s end_reason=%s",
            log.event,
            self._context.conversation_id,
            log.value.id,
            log.value.agent,
            log.value.system_prompt_name,
            log.value.end_reason,
        )
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("%s", log.model_dump_json())
