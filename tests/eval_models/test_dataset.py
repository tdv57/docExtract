import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from eval_models.dataset import Metric, load_dataset

from docextract.llm.types import ToolCall

USER = {"role": "user", "content": "Voici une annonce"}


def test_loads_conversation_and_metrics(tmp_path: Path):
    tool_calls = {
        "role": "assistant_tool_calls",
        "content": "",
        "tool_calls": [{"id": "1", "name": "extract_job_posting", "arguments": "{}"}],
    }
    tool_result = {"role": "tool", "content": "Résultat", "tool_call_id": "1"}
    _write_dataset(tmp_path, [USER, tool_calls, tool_result, USER])

    dataset = load_dataset("extract_job_posting", tmp_path)

    assert dataset.metrics == [Metric("fidelity", "Juge la fidélité")]
    assert dataset.samples[0].name == "annonce"
    assert dataset.samples[0].messages == [
        USER,
        {**tool_calls, "tool_calls": [ToolCall("1", "extract_job_posting", "{}")]},
        tool_result,
        USER,
    ]


@pytest.mark.parametrize(
    "messages",
    [
        [],
        [USER, {"role": "assistant", "content": "Bonjour"}],
        [{"role": "system", "content": "Consignes"}, USER],
        [{"role": "inconnu", "content": "Bonjour"}],
    ],
)
def test_rejects_invalid_conversation(tmp_path: Path, messages: list[dict[str, str]]):
    _write_dataset(tmp_path, messages)

    with pytest.raises(ValueError):
        load_dataset("extract_job_posting", tmp_path)


def _write_dataset(datasets_dir: Path, messages: Sequence[object]) -> None:
    directory = datasets_dir / "extract_job_posting"
    (directory / "samples").mkdir(parents=True)
    (directory / "metrics").mkdir()
    (directory / "samples" / "annonce.json").write_text(json.dumps(messages), encoding="utf-8")
    (directory / "metrics" / "fidelity.md").write_text("Juge la fidélité\n", encoding="utf-8")
