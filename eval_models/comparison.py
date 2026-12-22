import asyncio
import logging
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from docextract.tools.types import Tool
from eval_models.dataset import Metric, Sample
from eval_models.judge import AskJudge, MetricJudgement, judge_sample
from eval_models.measured_turn import MeasuredAgent, MeasuredTurn

logger = logging.getLogger(__name__)


class SampleComparison(BaseModel):
    sample_name: str
    first_agent_turn: MeasuredTurn
    second_agent_turn: MeasuredTurn
    judgements: list[MetricJudgement]


class ModelComparisonReport(BaseModel):
    created_at: datetime
    dataset: str
    first_model: str
    second_model: str
    judge_model: str
    agent_prompt_name: str
    judge_prompt_name: str
    comparisons: list[SampleComparison]


async def compare_sample(
    first_agent: MeasuredAgent,
    second_agent: MeasuredAgent,
    ask_judge: AskJudge,
    sample: Sample,
    metrics: Sequence[Metric],
    tools: Sequence[Tool[Any]],
    max_agent_iterations: int,
) -> SampleComparison:
    first_agent_turn, second_agent_turn = await asyncio.gather(
        first_agent.run_agent(sample.messages, tools, max_agent_iterations),
        second_agent.run_agent(sample.messages, tools, max_agent_iterations),
    )
    judgements: list[MetricJudgement] = []
    if first_agent_turn.error is None and second_agent_turn.error is None:
        logger.info("%s : jugement de %d métrique(s) dans les deux ordres", sample.name, len(metrics))
        judgements = await judge_sample(
            ask_judge,
            sample,
            metrics,
            tools,
            first_agent.model,
            first_agent_turn.messages,
            second_agent.model,
            second_agent_turn.messages,
        )
    else:
        logger.warning("%s : pas de jugement, au moins un des deux tours a échoué", sample.name)
    return SampleComparison(
        sample_name=sample.name,
        first_agent_turn=first_agent_turn,
        second_agent_turn=second_agent_turn,
        judgements=judgements,
    )
