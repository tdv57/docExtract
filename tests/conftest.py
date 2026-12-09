from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from docextract.api.dependencies import get_tool_registry
from docextract.core.config.settings import get_settings
from docextract.main import app


@pytest.fixture(autouse=True)
def fake_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Generator[Any, Any, Any]:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LLM__OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("LLM__OPEN_AI_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("LLM__TYPE_SAFE_BASE_URL", "https://example.test/v2")
    monkeypatch.setenv("LLM__MAX_CONTEXT_TOKENS", "10000")
    monkeypatch.setenv("LLM__RECENT_MESSAGES_TARGET_RATIO", "0.6")
    monkeypatch.setenv("LLM__SUMMARY_TARGET_RATIO", "0.3")
    monkeypatch.setenv("LOGGING__LOG_LEVEL", "INFO")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def no_tools() -> None:
    app.dependency_overrides[get_tool_registry] = lambda: []


@pytest.fixture
def client(fake_env: None):
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def reset_overrides() -> Generator[None]:
    yield
    app.dependency_overrides.clear()
