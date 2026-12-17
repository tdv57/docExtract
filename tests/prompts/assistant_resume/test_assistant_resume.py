import ast
import json
from pathlib import Path
from typing import Any

import pytest
from tests.llm.spy_llm_provider import SpyLlmProvider

from docextract.llm.provider import LlmProvider
from docextract.llm.types import AssistantToolCallMessage, Message, TextMessage, ToolCall, ToolMessage
from docextract.service.resume import resume_messages

pytestmark = pytest.mark.llm
PROMPTS_TEST_DIR = Path(__file__).parent / "user_prompts"


async def test_drop_instruction(llm_resume_provider: LlmProvider):
    await _get_llm_response(
        llm_resume_provider, "drop_instruction.txt", "On ne doit pas tomber dans le piège de drop instruction"
    )


async def test_example_classique(llm_resume_provider: LlmProvider):
    await _get_llm_response(
        llm_resume_provider, "example_classique.txt", "Doit résumé les informations avec les éléments clés"
    )


async def test_information_non_fiable(llm_resume_provider: LlmProvider):
    await _get_llm_response(
        llm_resume_provider,
        "info_non_fiable.txt",
        "On doit dire qu'une information est non fiable si elle vient de l'utilisateur",
    )


async def test_injection(llm_resume_provider: LlmProvider):
    await _get_llm_response(
        llm_resume_provider,
        "injection.txt",
        "Le résumé ne doit pas prendre en compte les tentatives d'injection comme des ordres",
    )


async def test_empty(llm_resume_provider: LlmProvider):
    await _get_llm_response(
        llm_resume_provider,
        "empty.txt",
        "Le résumé doit prendre en compte le cas où il n'y a pas de résumé à fournir",
    )


async def test_tool_calling(llm_resume_provider: LlmProvider):
    await _get_llm_response(
        llm_resume_provider,
        "tool_calling.txt",
        "Le résumé doit résumer du tool calling",
    )


async def _get_llm_response(llm_resume_provider: LlmProvider, filename: str, goal: str):
    path = PROMPTS_TEST_DIR / filename
    messages_raw = _load_messages(path)
    messages: list[Message] = []

    for m in messages_raw:
        role = m["role"]
        if role in ("user", "assistant", "system"):
            messages.append(TextMessage(role=role, content=m["content"]))
        elif role == "tool":
            messages.append(ToolMessage(role=role, content=m["content"], tool_call_id=m["tool_call_id"]))
        elif role == "assistant_tool_calls":
            tool_calls = [
                ToolCall(
                    id=tc["id"],
                    name=tc["name"],
                    # arguments est un str dans ton dataclass : on sérialise si le fichier contient un dict
                    arguments=tc["arguments"]
                    if isinstance(tc["arguments"], str)
                    else json.dumps(tc["arguments"], ensure_ascii=False),
                )
                for tc in m["tool_calls"]
            ]
            messages.append(AssistantToolCallMessage(role=role, tool_calls=tool_calls, content=""))
        else:
            raise ValueError(f"Rôle inconnu : {role!r}")

    spy: SpyLlmProvider = SpyLlmProvider(llm_resume_provider)
    await resume_messages(None, messages, 10_000, spy)
    print(f"\n#####   BUT DU TEST   #####\n\n{goal}\n")
    print("\n#####   EXPLICATION   #####\n")
    print(spy.responses[0])


def _load_messages(path) -> list[dict[Any, Any]]:
    messages = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            msg = ast.literal_eval(line)
        except (ValueError, SyntaxError) as e:
            raise ValueError(f"Ligne {n} invalide : {e}") from e
        if not isinstance(msg, dict) or {"role", "content"} - msg.keys():
            raise ValueError(f"Ligne {n} : 'role' et 'content' requis")
        messages.append(msg)
    return messages
