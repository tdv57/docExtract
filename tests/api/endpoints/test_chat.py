import json
from collections.abc import Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter, ValidationError
from tests.fake_llm import FakeProvider, use_fake_llm_provider

from docextract.api.schemas.chat import ChatRequest
from docextract.enums.sse_event_enum import SseEventEnum
from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.service.history import _HISTORY


@pytest.fixture(autouse=True)
def clean_history() -> Generator[None]:
    _HISTORY.clear()
    yield
    _HISTORY.clear()


def parse_sse(body: str) -> list[tuple[str, Any]]:
    events = []
    for block in body.replace("\r\n", "\n").strip().split("\n\n"):
        event = "message"
        data_lines: list[str] = []

        for line in block.splitlines():
            if line.startswith(":"):
                continue
            name, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if name == "event":
                event = value
            elif name == "data":
                data_lines.append(value)

        if data_lines:
            events.append((event, json.loads("\n".join(data_lines))))
    return events


def post_chat(client: TestClient, message: str = "Bonjour", conversation_id: str = "c1"):
    return client.post("/api/chat", json={"conversation_id": conversation_id, "message": message})


def test_chat_streams_deltas_then_done(client: TestClient):
    use_fake_llm_provider(FakeProvider(["Bon", "jour"]))

    response = post_chat(client)

    sse_response = parse_sse(response.text)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert sse_response == [
        (SseEventEnum.CHAT, {"type": "text_delta", "text": "Bon"}),
        (SseEventEnum.CHAT, {"type": "text_delta", "text": "jour"}),
        (SseEventEnum.CHAT, {"type": "done"}),
    ]


def test_chat_streams_error(client: TestClient):
    use_fake_llm_provider(FakeProvider(["Bon", "jour"], error=DocExtractError(ErrorCode.LLM_ERROR, "boom")))

    response = post_chat(client)

    sse_response = parse_sse(response.text)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert sse_response == [
        (SseEventEnum.CHAT, {"type": "text_delta", "text": "Bon"}),
        (SseEventEnum.CHAT, {"type": "text_delta", "text": "jour"}),
        (SseEventEnum.CHAT, {"type": "error", "message": "boom"}),
    ]


def test_chat_streams_error_after_first_token(client: TestClient):
    use_fake_llm_provider(
        FakeProvider(tokens=["Bon", "jour"], error_after=1, error=DocExtractError(ErrorCode.LLM_ERROR, "boom"))
    )

    response = post_chat(client)
    sse_response = parse_sse(response.text)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert sse_response == [
        (SseEventEnum.CHAT, {"type": "text_delta", "text": "Bon"}),
        (SseEventEnum.CHAT, {"type": "error", "message": "boom"}),
    ]


def test_history_is_saved(client: TestClient):
    fake = FakeProvider(["Sa", "lut"])
    use_fake_llm_provider(fake)

    post_chat(client, "Bonjour")
    post_chat(client, "Et toi ?")

    second_call = fake.calls[1]

    assert [m["role"] for m in second_call] == ["system", "user", "assistant", "user"]
    assert second_call[1]["content"] == "Bonjour"
    assert second_call[2]["content"] == "Salut"
    assert second_call[3]["content"] == "Et toi ?"


def test_history_not_updated_if_failed(client: TestClient):
    fake = FakeProvider([], error=DocExtractError(ErrorCode.LLM_ERROR, "boom"))
    use_fake_llm_provider(fake)

    try:
        post_chat(client, "Bonjour")
        post_chat(client, "Et toi ?")
    except DocExtractError:
        ...
    second_call = fake.calls[1]
    assert [m["role"] for m in second_call] == ["system", "user"]
    assert second_call[1]["content"] == "Et toi ?"


def test_isolated_history_with_different_conversation_id(client: TestClient):
    fake = FakeProvider(["Bonjour"])
    use_fake_llm_provider(fake)

    post_chat(client, "Bonjour", "c1")
    post_chat(client, "Et toi ?", "c2")

    first_call = fake.calls[0]
    second_call = fake.calls[1]
    assert [m["role"] for m in first_call] == ["system", "user"]
    assert first_call[1]["content"] == "Bonjour"
    assert [m["role"] for m in second_call] == ["system", "user"]
    assert second_call[1]["content"] == "Et toi ?"


def test_chat_rejects_empty_message(client: TestClient):
    use_fake_llm_provider(FakeProvider([]))
    assert post_chat(client, message="").status_code == 422


def test_error_event_requires_message():
    with pytest.raises(ValidationError):
        TypeAdapter(ChatRequest).validate_python({"type": "error"})
