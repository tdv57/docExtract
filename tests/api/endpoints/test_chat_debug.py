import logging
from collections.abc import Generator
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from openai import OpenAIError
from tests.api.endpoints.helpers import use_fake_llm_provider
from tests.fake_llm import FakeLLM
from tests.llm.fake_provider import FakeProvider
from tests.llm_helper import get_message_with_n_tokens

from docextract.core.config.settings import get_settings
from docextract.core.conversation_journal_store import get_conversation_journal_store
from docextract.core.llm_client import get_base_llm_provider
from docextract.llm.openai_provider import OpenAIProvider
from docextract.main import app
from docextract.observability.conversation_journal import ConversationJournalStore
from docextract.service.history import _HISTORY


@pytest.fixture(autouse=True)
def clean_history() -> Generator[None]:
    _HISTORY.clear()
    yield
    _HISTORY.clear()


@pytest.fixture(autouse=True)
def journal_store() -> ConversationJournalStore:
    store = ConversationJournalStore(timedelta(minutes=60))
    app.dependency_overrides[get_conversation_journal_store] = lambda: store
    return store


@pytest.fixture
def debug_enabled(fake_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEBUG__ENABLED", "true")
    get_settings.cache_clear()


def post_chat(client: TestClient, message: str = "Bonjour", conversation_id: str = "c1"):
    return client.post("/api/chat", json={"conversation_id": conversation_id, "message": message})


def get_debug(client: TestClient, conversation_id: str = "c1") -> Any:
    response = client.get(f"/api/chat/{conversation_id}/debug")
    assert response.status_code == 200
    return response.json()


def test_debug_is_disabled_by_default(
    client: TestClient, journal_store: ConversationJournalStore, caplog, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(logging.getLogger("docextract"), "propagate", True)
    use_fake_llm_provider(FakeProvider(["Bonjour"]), FakeProvider([]))

    post_chat(client)

    assert client.get("/api/chat/c1/debug").status_code == 404
    assert journal_store.get_logs("c1") == []
    assert "llm_exchange" not in caplog.text


def test_debug_returns_the_exchange(debug_enabled, client: TestClient):
    use_fake_llm_provider(FakeProvider(["Bon", "jour"]), FakeProvider([]))

    post_chat(client, "Salut")

    logs = get_debug(client)
    assert len(logs) == 1
    assert logs[0]["event"] == "llm_exchange"
    exchange = logs[0]["value"]
    assert exchange["agent"] == "assistant"
    assert exchange["system_prompt_name"] == "assistant_emploi/v2"
    assert exchange["end_reason"] == "completed"
    assert exchange["request"]["model"] == get_settings().llm.model
    assert [message["role"] for message in exchange["request"]["messages"]] == ["system", "user"]
    assert exchange["request"]["messages"][1]["content"] == "Salut"
    assert exchange["response"] == {"text": "Bonjour", "tool_calls": []}


def test_debug_includes_resume_exchange(debug_enabled, client: TestClient):
    long_answer = get_message_with_n_tokens(role="assistant", n_tokens=6000)["content"]
    use_fake_llm_provider(FakeProvider([long_answer]), FakeProvider(["Résumé"]))

    post_chat(client, "Bonjour")
    post_chat(client, "Et toi ?")

    exchanges = [log["value"] for log in get_debug(client)]
    assert [(exchange["agent"], exchange["system_prompt_name"]) for exchange in exchanges] == [
        ("assistant", "assistant_emploi/v2"),
        ("resume", "assistant_resume/v3"),
        ("assistant", "assistant_emploi/v2"),
    ]
    assert exchanges[1]["request"]["model"] == get_settings().llm.resume_model


def test_debug_does_not_mix_conversations(debug_enabled, client: TestClient):
    use_fake_llm_provider(FakeProvider(["Bonjour"]), FakeProvider([]))

    post_chat(client, "Message c1", "c1")
    post_chat(client, "Message c2", "c2")

    assert [log["value"]["request"]["messages"][1]["content"] for log in get_debug(client, "c1")] == ["Message c1"]
    assert [log["value"]["request"]["messages"][1]["content"] for log in get_debug(client, "c2")] == ["Message c2"]
    assert get_debug(client, "unknown") == []


def test_delete_chat_deletes_its_journal(debug_enabled, client: TestClient):
    use_fake_llm_provider(FakeProvider(["Bonjour"]), FakeProvider([]))
    post_chat(client)

    assert client.delete("/api/chat/c1").status_code == 204

    assert get_debug(client) == []


def test_debug_never_contains_the_api_key(debug_enabled, client: TestClient):
    api_key = get_settings().llm.openrouter_api_key.get_secret_value()
    openai_client = FakeLLM(["Bon"], error=OpenAIError(f"Incorrect API key provided: {api_key}"))
    use_fake_llm_provider(FakeProvider([]), FakeProvider([]))
    app.dependency_overrides[get_base_llm_provider] = lambda: OpenAIProvider(openai_client, "mymodel")  # type: ignore[arg-type]

    post_chat(client)

    response = client.get("/api/chat/c1/debug")
    assert response.json()[0]["value"]["end_reason"] == "failed"
    assert response.json()[0]["value"]["response"]["text"] == "Bon"
    assert api_key not in response.text
