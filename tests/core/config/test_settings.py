import pytest
from pydantic import ValidationError
from src.docextract.core.config.settings import Settings, _format_validation_error


def test_missing_env_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM__OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("LLM__OPEN_AI_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("LLM__TYPE_SAFE_BASE_URL", "https://example.test/v2")

    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None)

    message = _format_validation_error(exc_info.value)
    assert "LLM__OPENROUTER_API_KEY" in message
    assert ".env.example" in message

def test_hidden_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM__OPENROUTER_API_KEY", "secret_key")
    monkeypatch.setenv("LLM__OPEN_AI_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("LLM__TYPE_SAFE_BASE_URL", "https://example.test/v2")

    settings = Settings(_env_file=None)
    assert str(settings.llm.openrouter_api_key) == "**********"
