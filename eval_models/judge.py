import asyncio
import json
import logging
from collections.abc import Awaitable, Callable, Sequence
from typing import Any, Final, Literal
from xml.sax.saxutils import escape

from openai import AsyncOpenAI, LengthFinishReasonError
from pydantic import BaseModel, Field

from docextract.llm.types import LlmUsage, Message, TextMessage
from docextract.mapper.llm.open_ai import (
    map_chat_completion_to_llm_usage,
    map_messages_to_open_ai_messages,
    map_tool_definition_to_open_ai_tool,
)
from docextract.mapper.resume import map_message_to_xml_format
from docextract.tools.types import Tool
from eval_models.dataset import Metric, Sample
from eval_models.prompts import MODEL_JUDGE_PROMPT, load_eval_prompt

logger = logging.getLogger(__name__)

Winner = Literal["first", "second", "tie"]

TIE: Final = "tie"

JUDGE_TEMPERATURE = 0.7
JUDGE_MAX_TOKENS = 6_000

FIRST_THEN_SECOND: dict[str, Winner] = {"1": "first", "2": "second", TIE: TIE}
SECOND_THEN_FIRST: dict[str, Winner] = {"1": "second", "2": "first", TIE: TIE}


class JudgeVerdict(BaseModel):
    explanation: str = Field(
        description="Justification courte, en français, qui cite les éléments précis des réponses à comparer."
    )
    result: Literal["1", "2", "tie"] = Field(
        description="1 si la réponse 1 est meilleure, 2 si la réponse 2 est meilleure, tie si elles se valent."
    )


class JudgeAnswer(BaseModel):
    verdict: JudgeVerdict
    usage: LlmUsage | None


class JudgeAttempt(BaseModel):
    verdict: JudgeVerdict | None
    error: str | None
    usage: LlmUsage | None


class MetricJudgement(BaseModel):
    metric: str
    first_then_second: JudgeAttempt
    second_then_first: JudgeAttempt
    winner: str | None


AskJudge = Callable[[list[TextMessage]], Awaitable[JudgeAnswer]]


def build_ask_judge(client: AsyncOpenAI, model: str) -> AskJudge:
    async def ask_judge(messages: list[TextMessage]) -> JudgeAnswer:
        completion = await client.chat.completions.parse(
            model=model,
            messages=map_messages_to_open_ai_messages(messages),
            temperature=JUDGE_TEMPERATURE,
            max_tokens=JUDGE_MAX_TOKENS,
            response_format=JudgeVerdict,
            extra_body={"provider": {"require_parameters": True}},
        )
        verdict = completion.choices[0].message.parsed
        if verdict is None:
            raise ValueError("Le juge n'a pas rendu de verdict")
        return JudgeAnswer(verdict=verdict, usage=map_chat_completion_to_llm_usage(completion))

    return ask_judge


async def judge_sample(
    ask_judge: AskJudge,
    sample: Sample,
    metrics: Sequence[Metric],
    tools: Sequence[Tool[Any]],
    first_model: str,
    first: Sequence[Message],
    second_model: str,
    second: Sequence[Message],
) -> list[MetricJudgement]:
    winner_names: dict[Winner, str] = {"first": first_model, "second": second_model}
    return await asyncio.gather(
        *(_judge_metric(ask_judge, metric, sample.messages, tools, first, second, winner_names) for metric in metrics)
    )


async def _judge_metric(
    ask_judge: AskJudge,
    metric: Metric,
    conversation: Sequence[Message],
    tools: Sequence[Tool[Any]],
    first: Sequence[Message],
    second: Sequence[Message],
    winner_names: dict[Winner, str],
) -> MetricJudgement:
    first_then_second, second_then_first = await asyncio.gather(
        _attempt(ask_judge, f"{metric.name} A/B", _build_messages(metric, conversation, tools, first, second)),
        _attempt(ask_judge, f"{metric.name} B/A", _build_messages(metric, conversation, tools, second, first)),
    )
    winner = _find_winner(first_then_second, second_then_first)
    return MetricJudgement(
        metric=metric.name,
        first_then_second=first_then_second,
        second_then_first=second_then_first,
        winner=None if winner is None else winner_names.get(winner, winner),
    )


async def _attempt(ask_judge: AskJudge, label: str, messages: list[TextMessage]) -> JudgeAttempt:
    logger.debug("Juge %s : appel envoyé", label)
    try:
        answer = await ask_judge(messages)
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
        usage = map_chat_completion_to_llm_usage(e.completion) if isinstance(e, LengthFinishReasonError) else None
        logger.warning("Juge %s : échec : %s", label, error)
        return JudgeAttempt(verdict=None, error=error, usage=usage)
    logger.debug("Juge %s : résultat %s, %s", label, answer.verdict.result, answer.usage)
    return JudgeAttempt(verdict=answer.verdict, error=None, usage=answer.usage)


def _find_winner(first_then_second: JudgeAttempt, second_then_first: JudgeAttempt) -> Winner | None:
    if first_then_second.verdict is None or second_then_first.verdict is None:
        return None
    choice = FIRST_THEN_SECOND[first_then_second.verdict.result]
    return choice if choice == SECOND_THEN_FIRST[second_then_first.verdict.result] else TIE


def _build_messages(
    metric: Metric,
    conversation: Sequence[Message],
    tools: Sequence[Tool[Any]],
    response_1: Sequence[Message],
    response_2: Sequence[Message],
) -> list[TextMessage]:
    tool_definitions = [map_tool_definition_to_open_ai_tool(tool.tool_definition) for tool in tools]
    content = "\n\n".join(
        [
            f"<OUTILS>\n{escape(json.dumps(tool_definitions, ensure_ascii=False))}\n</OUTILS>",
            f"<CONVERSATION>\n{_format_messages(conversation)}\n</CONVERSATION>",
            f"<METRIQUE>\n{metric.instructions}\n</METRIQUE>",
            f"<REPONSE_1>\n{_format_messages(response_1)}\n</REPONSE_1>",
            f"<REPONSE_2>\n{_format_messages(response_2)}\n</REPONSE_2>",
        ]
    )
    return [
        TextMessage(role="system", content=load_eval_prompt(MODEL_JUDGE_PROMPT)),
        TextMessage(role="user", content=content),
    ]


def _format_messages(messages: Sequence[Message]) -> str:
    return "\n".join(map_message_to_xml_format(message) for message in messages)
