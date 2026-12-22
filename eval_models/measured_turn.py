import logging
from collections.abc import AsyncGenerator, Callable, Sequence
from time import perf_counter
from typing import Any

from openai import APIStatusError
from pydantic import BaseModel

from docextract.llm.provider import LlmProvider
from docextract.llm.types import LlmResponse, LlmStreamResponse, LlmUsage, Message, ToolChoice, ToolDefinition
from docextract.mapper.prompts import map_system_prompt
from docextract.prompts.prompt_reference import ASSISTANT_EMPLOI_PROMPT
from docextract.service.agent import run_agent_turn
from docextract.tools.types import Tool

logger = logging.getLogger(__name__)

Timer = Callable[[], float]


class LlmCallMeasure(BaseModel):
    duration_seconds: float
    usage: LlmUsage | None


class MeasuredTurn(BaseModel):
    messages: list[Message]
    error: str | None
    total_seconds: float
    llm_calls: list[LlmCallMeasure]


class MeasuredAgent:
    def __init__(self, model: str, llm_provider: LlmProvider, timer: Timer = perf_counter) -> None:
        self.model = model
        self._llm_provider = llm_provider
        self._timer = timer

    async def run_agent(
        self, conversation: Sequence[Message], tools: Sequence[Tool[Any]], max_agent_iterations: int
    ) -> MeasuredTurn:
        measuring_provider = _MeasuringProvider(self.model, self._llm_provider, self._timer)
        system_prompt = map_system_prompt(ASSISTANT_EMPLOI_PROMPT.path, ASSISTANT_EMPLOI_PROMPT.version)
        tool_registry = {tool.tool_definition.name: tool for tool in tools}
        turn_messages: list[Message] = []
        error: str | None = None
        started_at = self._timer()
        try:
            _, turn_messages = await run_agent_turn(
                [system_prompt, *conversation], tool_registry, measuring_provider, max_agent_iterations
            )
        except Exception as e:
            error = _describe_error(e)
        total_seconds = self._timer() - started_at
        if error is None:
            logger.info(
                "%s : tour terminé en %.1f s, %d appel(s)", self.model, total_seconds, len(measuring_provider.measures)
            )
        else:
            logger.warning("%s : tour en échec après %.1f s : %s", self.model, total_seconds, error)
        return MeasuredTurn(
            messages=turn_messages,
            error=error,
            total_seconds=total_seconds,
            llm_calls=measuring_provider.measures,
        )


class _MeasuringProvider(LlmProvider):
    def __init__(self, model: str, inner: LlmProvider, timer: Timer) -> None:
        self._model = model
        self._inner = inner
        self._timer = timer
        self.measures: list[LlmCallMeasure] = []

    async def complete(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> LlmResponse:
        call_number = len(self.measures) + 1
        logger.debug("%s : appel %d envoyé", self._model, call_number)
        started_at = self._timer()
        response = await self._inner.complete(messages, temperature=temperature, tools=tools, tool_choice=tool_choice)
        measure = LlmCallMeasure(duration_seconds=self._timer() - started_at, usage=response.usage)
        self.measures.append(measure)
        logger.debug(
            "%s : appel %d reçu en %.1f s, %s", self._model, call_number, measure.duration_seconds, measure.usage
        )
        return response

    def stream(
        self,
        messages: Sequence[Message],
        temperature: float = 0,
        tools: Sequence[ToolDefinition] = (),
        tool_choice: ToolChoice = "auto",
    ) -> AsyncGenerator[LlmStreamResponse, None]:
        raise NotImplementedError("L'évaluation n'utilise que complete()")

    async def aclose(self) -> None:
        await self._inner.aclose()


def _describe_error(error: Exception) -> str:
    cause = error.__cause__
    body = f" | {cause.body}" if isinstance(cause, APIStatusError) else ""
    return f"{type(error).__name__}: {error}{body}"
