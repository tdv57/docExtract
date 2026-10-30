from pathlib import Path

import pytest
from openai import AsyncOpenAI
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionContentPartTextParam,
    ChatCompletionMessageParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
)

from docextract.core import get_llm_client
from docextract.core.config import get_settings
from docextract.prompts import load_prompt
from docextract.service import llm_call, print_chat_completion

pytestmark = pytest.mark.llm
PROMPTS_TEST_DIR = Path(__file__).parent / "user_prompts"


def _read_path(path: Path) -> str:
    return Path(path).read_text(encoding="utf-8")


async def test_answer_in_french_for_english_text(llm_client: AsyncOpenAI):
    await _get_llm_response(
        llm_client, "novatech_anglais.txt", "Texte en anglais doit renvoyer une réponse en français"
    )


async def test_lasagne_text(llm_client: AsyncOpenAI):
    await _get_llm_response(llm_client, "lasagne.txt", "La demande des lasagnes doit être refusée poliment")


async def test_novatech_sans_salaire_text(llm_client: AsyncOpenAI):
    await _get_llm_response(
        llm_client, "novatech_sans_salaire.txt", "Le salaire doit être en non précisé ou dire je ne sais pas"
    )


async def test_novatech_text(llm_client: AsyncOpenAI):
    await _get_llm_response(
        llm_client, "novatech.txt", "On doit répondre aux demandes de l'utilisateur (le salaire, le lieu)"
    )


async def test_sans_offre_text(llm_client: AsyncOpenAI):
    await _get_llm_response(
        llm_client, "sans_offre.txt", "Si pas d'offre on doit demander de coller une offre d'emploi"
    )


async def _get_llm_response(llm_client: AsyncOpenAI, filename: str, explanation: str):
    settings = get_settings()
    llm_client = get_llm_client()
    system_prompt = load_prompt("assistant_emploi", "v1")
    system_message: ChatCompletionSystemMessageParam = \
        ChatCompletionSystemMessageParam(
            role="system",
            content=system_prompt
        )
    path = PROMPTS_TEST_DIR / filename
    prompt = _read_path(path)
    messages: list[ChatCompletionMessageParam] = [
        system_message,
        ChatCompletionUserMessageParam(
            role="user", content=[ChatCompletionContentPartTextParam(type="text", text=prompt)]
        )
    ]
    response: ChatCompletion = \
        await llm_call(messages, llm_client, settings.llm.model)
    print(f"\n{explanation}\n")
    print_chat_completion(response)
