import pytest
from eval_models.comparison import compare_sample
from eval_models.dataset import Metric, Sample
from eval_models.judge import JudgeAnswer, JudgeVerdict
from eval_models.measured_turn import MeasuredAgent
from openai import LengthFinishReasonError
from openai.types.chat import ChatCompletion
from openai.types.completion_usage import CompletionUsage

from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import LlmUsage, TextMessage
from docextract.tools.tool_registry import TOOL_REGISTRY
from tests.llm.fake_provider import FakeProvider

METRICS = [Metric("fidelity", "Juge la fidélité"), Metric("clarity", "Juge la clarté")]
USAGE = LlmUsage(prompt_tokens=100, completion_tokens=20, reasoning_tokens=5, total_tokens=120)


class FakeJudge:
    def __init__(self, luna_first: str, mistral_first: str) -> None:
        self.luna_first = luna_first
        self.mistral_first = mistral_first
        self.calls: list[list[TextMessage]] = []

    async def __call__(self, messages: list[TextMessage]) -> JudgeAnswer:
        self.calls.append(messages)
        content = messages[-1]["content"]
        result = self.luna_first if content.index("Réponse L") < content.index("Réponse M") else self.mistral_first
        verdict = JudgeVerdict.model_validate({"explanation": "Parce que", "result": result})
        return JudgeAnswer(verdict=verdict, usage=USAGE)


class LoopingJudge:
    async def __call__(self, messages: list[TextMessage]) -> JudgeAnswer:
        raise LengthFinishReasonError(
            completion=ChatCompletion.model_validate(
                {
                    "id": "1",
                    "object": "chat.completion",
                    "created": 0,
                    "model": "judge",
                    "choices": [],
                    "usage": CompletionUsage(prompt_tokens=100, completion_tokens=16000, total_tokens=16100),
                }
            )
        )


@pytest.mark.parametrize(
    ("luna_first", "mistral_first", "winner"),
    [
        ("1", "2", "luna"),
        ("2", "1", "mistral"),
        ("tie", "tie", "tie"),
        ("1", "1", "tie"),
        ("1", "tie", "tie"),
    ],
)
async def test_winner_must_be_preferred_in_both_orders(luna_first: str, mistral_first: str, winner: str):
    comparison = await _compare(FakeJudge(luna_first, mistral_first))

    assert [(judgement.metric, judgement.winner) for judgement in comparison.judgements] == [
        ("fidelity", winner),
        ("clarity", winner),
    ]


async def test_judge_is_called_twice_per_metric_with_a_single_metric():
    judge = FakeJudge("tie", "tie")

    await _compare(judge)

    contents = [messages[-1]["content"] for messages in judge.calls]
    assert len(contents) == 4
    assert sum("Juge la fidélité" in content for content in contents) == 2
    assert sum("Juge la clarté" in content for content in contents) == 2
    assert not any("Juge la fidélité" in content and "Juge la clarté" in content for content in contents)
    assert all("Texte de la demande" in content for content in contents)


async def test_both_orders_of_a_metric_share_everything_before_the_responses():
    judge = FakeJudge("tie", "tie")

    await _compare(judge)

    prefixes = [messages[-1]["content"].split("<REPONSE_1>")[0] for messages in judge.calls]
    assert len(set(prefixes)) == len(METRICS)
    assert all("Juge la" in prefix for prefix in prefixes)


async def test_judge_is_not_called_when_a_turn_fails():
    judge = FakeJudge("1", "2")
    failing = FakeProvider(tokens=[], error=DocExtractError(ErrorCode.LLM_ERROR, "panne"))

    comparison = await _compare(judge, first_provider=failing)

    assert judge.calls == []
    assert comparison.judgements == []
    assert comparison.first_agent_turn.error is not None
    assert comparison.second_agent_turn.error is None


async def test_invalid_verdict_is_recorded_without_winner():
    comparison = await _compare(FakeJudge("1", "invalide"))

    judgement = comparison.judgements[0]
    assert judgement.winner is None
    assert judgement.first_then_second.error is None
    assert judgement.first_then_second.usage == USAGE
    assert judgement.second_then_first.error is not None
    assert judgement.second_then_first.usage is None


async def test_usage_of_a_judge_stopped_by_the_length_limit_is_recorded():
    comparison = await _compare(LoopingJudge())

    attempt = comparison.judgements[0].first_then_second
    assert attempt.verdict is None
    assert attempt.error is not None
    assert attempt.usage == LlmUsage(
        prompt_tokens=100, completion_tokens=16000, reasoning_tokens=None, total_tokens=16100
    )


async def _compare(judge: FakeJudge | LoopingJudge, first_provider: FakeProvider | None = None):
    return await compare_sample(
        MeasuredAgent("luna", first_provider or FakeProvider(tokens=["Réponse L"])),
        MeasuredAgent("mistral", FakeProvider(tokens=["Réponse M"])),
        judge,
        Sample("annonce", [TextMessage(role="user", content="Texte de la demande")]),
        METRICS,
        TOOL_REGISTRY,
        5,
    )
