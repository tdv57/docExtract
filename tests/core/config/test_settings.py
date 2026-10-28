import pytest
from fastapi.testclient import TestClient
from src.docextract.core.config.settings import get_settings
from src.docextract.main import app


def test_missing_env_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM__OPENROUTER_API_KEY", raising=False)

    with pytest.raises(RuntimeError) as exc_info:
        get_settings()

    message = str(exc_info.value)
    assert "LLM__OPENROUTER_API_KEY" in message
    assert ".env.example" in message


def test_hidden_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_settings()
    assert str(settings.llm.openrouter_api_key) == "**********"


def test_app_fail_fast_with_missing_env_variables(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("LLM__OPENROUTER_API_KEY", raising=False)

    with pytest.raises(RuntimeError) as exc_info, TestClient(app):
        pass

    message = str(exc_info.value)
    assert "LLM__OPENROUTER_API_KEY" in message
    assert ".env.example" in message
