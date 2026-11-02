from pathlib import Path

import pytest

from docextract.llm.provider import LlmProvider
from docextract.llm.types import LlmResponse, Message
from docextract.prompts import load_prompt

pytestmark = pytest.mark.llm
PROMPTS_TEST_DIR = Path(__file__).parent / "user_prompts"


def _read_path(path: Path) -> str:
    return Path(path).read_text(encoding="utf-8")


async def test_answer_in_french_for_english_text(llm_provider: LlmProvider):
    await _get_llm_response(
        llm_provider, "novatech_anglais.txt", "Texte en anglais doit renvoyer une réponse en français"
    )


async def test_lasagne_text(llm_provider: LlmProvider):
    await _get_llm_response(llm_provider, "lasagne.txt", "La demande des lasagnes doit être refusée poliment")


async def test_novatech_sans_salaire_text(llm_provider: LlmProvider):
    await _get_llm_response(
        llm_provider, "novatech_sans_salaire.txt", "Le salaire doit être en non précisé ou dire je ne sais pas"
    )


async def test_novatech_text(llm_provider: LlmProvider):
    await _get_llm_response(
        llm_provider, "novatech.txt", "On doit répondre aux demandes de l'utilisateur (le salaire, le lieu)"
    )


async def test_sans_offre_text(llm_provider: LlmProvider):
    await _get_llm_response(
        llm_provider, "sans_offre.txt", "Si pas d'offre on doit demander de coller une offre d'emploi"
    )


async def _get_llm_response(llm_provider: LlmProvider, filename: str, explanation: str):
    system_prompt = load_prompt("assistant_emploi", "v1")
    system_message: Message = Message(role="system", content=system_prompt)
    path = PROMPTS_TEST_DIR / filename
    prompt = _read_path(path)
    messages: list[Message] = [system_message, Message(role="user", content=prompt)]
    response: LlmResponse = await llm_provider.complete(messages)
    print(f"\n{explanation}\n")
    print(response)
