import pytest

from docextract.prompts import load_prompt


def test_load_prompt():
    prompt = load_prompt("assistant_emploi", "v1")
    assert prompt


def test_load_prompt_unknown_version():
    with pytest.raises(FileNotFoundError):
        load_prompt("assistant_emploi", "v666")


def test_load_prompt_unknown_path():
    with pytest.raises(FileNotFoundError):
        load_prompt("unknown", "v1")
