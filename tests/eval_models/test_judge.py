import json
from typing import Any

import httpx2
from eval_models.judge import JudgeAnswer, JudgeVerdict, build_ask_judge
from openai import AsyncOpenAI

from docextract.llm.types import LlmUsage, TextMessage


async def test_requests_structured_output_and_parses_verdict():
    requests: list[dict[str, Any]] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        requests.append(json.loads(request.content))
        verdict = JudgeVerdict(explanation="Parce que", result="2")
        return httpx2.Response(
            200,
            json={
                "id": "1",
                "object": "chat.completion",
                "created": 0,
                "model": "judge",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": verdict.model_dump_json()},
                    }
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
            },
        )

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(answer))
    async with AsyncOpenAI(api_key="test", base_url="https://example.test/v1", http_client=http_client) as client:
        judge_answer = await build_ask_judge(client, "judge")([TextMessage(role="user", content="Juge")])

    assert judge_answer == JudgeAnswer(
        verdict=JudgeVerdict(explanation="Parce que", result="2"),
        usage=LlmUsage(prompt_tokens=100, completion_tokens=20, reasoning_tokens=None, total_tokens=120),
    )
    assert requests[0]["response_format"]["type"] == "json_schema"
    assert requests[0]["response_format"]["json_schema"]["strict"] is True
    assert requests[0]["provider"] == {"require_parameters": True}
