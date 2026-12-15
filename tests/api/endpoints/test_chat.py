import json
from collections.abc import Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, TypeAdapter, ValidationError
from tests.api.endpoints.helpers import use_fake_llm_provider
from tests.llm.fake_provider import FakeProvider
from tests.llm_helper import get_message_with_n_tokens

from docextract.api.dependencies import get_tool_registry
from docextract.api.schemas.chat import ChatRequest
from docextract.core.config.settings import get_settings
from docextract.enums.sse_event_enum import SseEventEnum
from docextract.exceptions.doc_extract_error import DocExtractError
from docextract.exceptions.error_code import ErrorCode
from docextract.llm.types import TextMessage, ToolDefinition
from docextract.main import app
from docextract.models.agent import ToolSuccessReply
from docextract.service.history import _HISTORY, History
from docextract.tools.types import Tool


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


def delete_chat(client: TestClient, conversation_id: str = "c1"):
    return client.delete(f"/api/chat/{conversation_id}")


def test_chat_streams_deltas_then_done(client: TestClient):
    use_fake_llm_provider(FakeProvider(["Bon", "jour"]), FakeProvider(["Rés", "umé"]))

    response = post_chat(client)

    sse_response = parse_sse(response.text)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert sse_response == [
        ("chat", {"type": "text_delta", "text": "Bon"}),
        ("chat", {"type": "text_delta", "text": "jour"}),
        ("chat", {"type": "done"}),
    ]


class FakeToolArgs(BaseModel):
    value: str


def fake_tool_func(arguments_json: str) -> FakeToolArgs:
    return FakeToolArgs.model_validate_json(arguments_json)


def fake_tool_reply(*, content: FakeToolArgs) -> ToolSuccessReply:
    raise NotImplementedError


def test_chat_passes_tool_registry_to_llm(client: TestClient):
    fake_tool = Tool[FakeToolArgs](
        tool_definition=ToolDefinition(name="fake_tool", description="Outil de test", parameters=FakeToolArgs),
        func=fake_tool_func,
        tool_reply=fake_tool_reply,
    )
    app.dependency_overrides[get_tool_registry] = lambda: [fake_tool]
    provider = FakeProvider(["Bon", "jour"])
    use_fake_llm_provider(provider, FakeProvider(["Rés", "umé"]))

    post_chat(client)

    assert provider.calls[0].tool_definitions == [fake_tool.tool_definition]


def test_chat_streams_error(client: TestClient):
    use_fake_llm_provider(
        FakeProvider(["Bon", "jour"], error=DocExtractError(ErrorCode.LLM_ERROR, "boom")), FakeProvider(["Rés", "umé"])
    )

    response = post_chat(client)

    sse_response = parse_sse(response.text)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert sse_response == [
        ("chat", {"type": "text_delta", "text": "Bon"}),
        ("chat", {"type": "text_delta", "text": "jour"}),
        ("chat", {"type": "error", "message": "boom"}),
    ]


def test_chat_streams_error_after_first_token(client: TestClient):
    use_fake_llm_provider(
        FakeProvider(tokens=["Bon", "jour"], error_after=1, error=DocExtractError(ErrorCode.LLM_ERROR, "boom")),
        FakeProvider(["Rés", "umé"]),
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
    fake_resume = FakeProvider(["Rés", "umé"])
    use_fake_llm_provider(fake, fake_resume)

    post_chat(client, "Bonjour")
    post_chat(client, "Et toi ?")

    second_call = fake.calls[1].messages

    assert [m["role"] for m in second_call] == ["system", "user", "assistant", "user"]
    assert second_call[1]["content"] == "Bonjour"
    assert second_call[2]["content"] == "Salut"
    assert second_call[3]["content"] == "Et toi ?"


def test_resume_used_and_saved(client: TestClient):
    env = get_settings()
    message = " a" * (int(History.RECENT_MESSAGES_RATIO * env.llm.max_context_tokens))
    fake = FakeProvider([message])
    fake_resume = FakeProvider(["Rés", "umé"])
    use_fake_llm_provider(fake, fake_resume)

    post_chat(client, "Bonjour")
    post_chat(client, "Et toi ?")
    post_chat(client, "Et toi ?")

    second_call = fake.calls[1].messages
    third_call = fake.calls[2].messages

    assert [m["role"] for m in second_call] == ["system", "user", "user"]
    assert second_call[1]["content"] == "Résumé"
    assert second_call[2]["content"] == "Et toi ?"

    assert [m["role"] for m in third_call] == ["system", "user", "user"]
    assert third_call[1]["content"] == "Résumé\nRésumé"
    assert third_call[2]["content"] == "Et toi ?"


def test_resume_not_updated_if_no_resume(client: TestClient):
    env = get_settings()
    message = " a" * (int(History.RECENT_MESSAGES_RATIO * env.llm.max_context_tokens))
    fake = FakeProvider([message])
    fake_resume = FakeProvider(["Aucun contenu à résumer"])
    use_fake_llm_provider(fake, fake_resume)

    post_chat(client, "Bonjour")
    post_chat(client, "Et toi ?")
    post_chat(client, "Et toi ?")

    second_call = fake.calls[1].messages
    third_call = fake.calls[2].messages

    assert [m["role"] for m in second_call] == ["system", "user"]
    assert second_call[1]["content"] == "Et toi ?"

    assert [m["role"] for m in third_call] == ["system", "user"]
    assert third_call[1]["content"] == "Et toi ?"


def test_history_not_updated_if_failed(client: TestClient):
    fake = FakeProvider([], error=DocExtractError(ErrorCode.LLM_ERROR, "boom"))
    use_fake_llm_provider(fake, FakeProvider(["Rés", "umé"]))

    try:
        post_chat(client, "Bonjour")
        post_chat(client, "Et toi ?")
    except DocExtractError:
        ...
    second_call = fake.calls[1].messages
    assert [m["role"] for m in second_call] == ["system", "user"]
    assert second_call[1]["content"] == "Et toi ?"


def test_isolated_history_with_different_conversation_id(client: TestClient):
    fake = FakeProvider(["Bonjour"])
    use_fake_llm_provider(fake, FakeProvider(["Rés", "umé"]))

    post_chat(client, "Bonjour", "c1")
    post_chat(client, "Et toi ?", "c2")

    first_call = fake.calls[0].messages
    second_call = fake.calls[1].messages
    assert [m["role"] for m in first_call] == ["system", "user"]
    assert first_call[1]["content"] == "Bonjour"
    assert [m["role"] for m in second_call] == ["system", "user"]
    assert second_call[1]["content"] == "Et toi ?"


def test_chat_rejects_empty_message(client: TestClient):
    use_fake_llm_provider(FakeProvider([]), FakeProvider([]))
    assert post_chat(client, message="").status_code == 422


def test_error_event_requires_message():
    with pytest.raises(ValidationError):
        TypeAdapter(ChatRequest).validate_python({"type": "error"})


def test_delete_chat_return_204_and_empty_body(client: TestClient):
    _HISTORY["c1"] = History("c1", TextMessage(role="system", content="system"), [], 1000, 0.6, 0.3)
    _HISTORY["c1"].apply_round(
        get_message_with_n_tokens(role="user", n_tokens=20, tag="u1"),
        get_message_with_n_tokens(role="assistant", n_tokens=20, tag="a1"),
        0,
        "",
    )
    res = delete_chat(client)
    assert res.status_code == 204
    assert res.content == b""
    assert "c1" not in _HISTORY


def test_delete_unknown_id_return_204(client: TestClient):
    assert delete_chat(client).status_code == 204
    assert delete_chat(client).status_code == 204


def test_history_is_empty_after_delete(client: TestClient):
    fake = FakeProvider(["Bonjour"])
    use_fake_llm_provider(fake, FakeProvider(["Rés", "umé"]))
    post_chat(client, "Bonjour", "c1")
    post_chat(client, "ça va", "c1")
    assert fake.calls[-1].messages[1:] == [
        {"role": "user", "content": "Bonjour"},
        {"role": "assistant", "content": "Bonjour"},
        {"role": "user", "content": "ça va"},
    ]
    delete_chat(client, "c1")
    post_chat(client, "et toi?", "c1")
    assert fake.calls[-1].messages[1:] == [{"role": "user", "content": "et toi?"}]
