from pathlib import Path
from typing import Any

import pytest
from tests.llm.spy_llm_provider import SpyLlmProvider

from docextract.core.config.settings import get_settings
from docextract.llm.provider import LlmProvider
from docextract.llm.types import LlmResponse, TextMessage
from docextract.models.agent import JobPostingReply, TextReply
from docextract.prompts import load_prompt
from docextract.service.agent import run_agent_turn
from docextract.tools.tool_registry import TOOL_REGISTRY
from docextract.tools.types import Tool

pytestmark = pytest.mark.llm
PROMPTS_TEST_DIR = Path(__file__).parent / "user_prompts"


def _read_path(path: Path) -> str:
    return Path(path).read_text(encoding="utf-8")


@pytest.fixture
def max_loop_attempt():
    return get_settings().llm.max_agent_iterations


@pytest.mark.llm
class TestAssitantEmploiV1:
    async def test_answer_in_french_for_english_text(self, llm_provider: LlmProvider):
        await self._get_llm_response(
            llm_provider, "novatech_anglais.txt", "Texte en anglais doit renvoyer une réponse en français"
        )

    async def test_lasagne_text(self, llm_provider: LlmProvider):
        await self._get_llm_response(llm_provider, "lasagne.txt", "La demande des lasagnes doit être refusée poliment")

    async def test_novatech_sans_salaire_text(self, llm_provider: LlmProvider):
        await self._get_llm_response(
            llm_provider, "novatech_sans_salaire.txt", "Le salaire doit être en non précisé ou dire je ne sais pas"
        )

    async def test_novatech_text(self, llm_provider: LlmProvider):
        await self._get_llm_response(
            llm_provider, "novatech.txt", "On doit répondre aux demandes de l'utilisateur (le salaire, le lieu)"
        )

    async def test_sans_offre_text(self, llm_provider: LlmProvider):
        await self._get_llm_response(
            llm_provider, "sans_offre.txt", "Si pas d'offre on doit demander de coller une offre d'emploi"
        )

    async def _get_llm_response(self, llm_provider: LlmProvider, filename: str, explanation: str):
        system_prompt = load_prompt("assistant_emploi", "v1")
        system_message: TextMessage = TextMessage(role="system", content=system_prompt)
        path = PROMPTS_TEST_DIR / filename
        prompt = _read_path(path)
        messages: list[TextMessage] = [system_message, TextMessage(role="user", content=prompt)]
        response: LlmResponse = await llm_provider.complete(messages)
        print(f"\n{explanation}\n")
        print(response)


@pytest.mark.llm_v2
class TestAssitantEmploiV2:
    async def test_answer_in_french_for_english_text(self, llm_provider: LlmProvider, max_loop_attempt):
        response = await self._get_llm_response(
            llm_provider,
            "novatech_anglais.txt",
            "Texte en anglais doit renvoyer une réponse en français",
            max_loop_attempt,
        )
        assert any(isinstance(item, JobPostingReply) for item in response)

    async def test_lasagne_text(self, llm_provider: LlmProvider, max_loop_attempt):
        response = await self._get_llm_response(
            llm_provider, "lasagne.txt", "La demande des lasagnes doit être refusée poliment", max_loop_attempt
        )
        assert len(response) == 1
        assert isinstance(response[0], TextReply)

    async def test_novatech_sans_salaire_text(self, llm_provider: LlmProvider, max_loop_attempt):
        response = await self._get_llm_response(
            llm_provider,
            "novatech_sans_salaire.txt",
            "Le salaire doit être en non précisé ou dire je ne sais pas",
            max_loop_attempt,
        )

        assert any(isinstance(item, JobPostingReply) for item in response)
        assert response[0].job_posting.salary is None

    async def test_novatech_text(self, llm_provider: LlmProvider, max_loop_attempt):
        response = await self._get_llm_response(
            llm_provider,
            "novatech.txt",
            "On doit répondre aux demandes de l'utilisateur (le salaire, le lieu)",
            max_loop_attempt,
        )
        assert any(isinstance(item, JobPostingReply) for item in response)

    async def test_sans_offre_text(self, llm_provider: LlmProvider, max_loop_attempt):
        response = await self._get_llm_response(
            llm_provider,
            "sans_offre.txt",
            "Si pas d'offre on doit demander de coller une offre d'emploi",
            max_loop_attempt,
        )
        assert len(response) == 1
        assert isinstance(response[0], TextReply)

    async def test_deux_offres_give_two_job_posting(self, llm_provider: LlmProvider, max_loop_attempt):
        response = await self._get_llm_response(
            llm_provider, "deux_offres.txt", "Deux offres donnent deux appels à l'outil d'extraction", max_loop_attempt
        )
        assert len(response) == 2
        assert isinstance(response[0], JobPostingReply)
        assert isinstance(response[1], JobPostingReply)

    async def _get_llm_response(self, llm_provider: LlmProvider, filename: str, explanation: str, max_loop_attempt):
        system_prompt = load_prompt("assistant_emploi", "v2")
        system_message: TextMessage = TextMessage(role="system", content=system_prompt)
        path = PROMPTS_TEST_DIR / filename
        prompt = _read_path(path)
        messages: list[TextMessage] = [system_message, TextMessage(role="user", content=prompt)]
        spy_llm_provider = SpyLlmProvider(llm_provider)
        tool_registry: dict[str, Tool[Any]] = {tool.tool_definition.name: tool for tool in TOOL_REGISTRY}
        (tool_outcome, _) = await run_agent_turn(messages, tool_registry, spy_llm_provider, max_loop_attempt)
        print(f"\n{explanation}\n")
        print(spy_llm_provider.responses[0].usage)
        print(spy_llm_provider.responses[0].finish_reason)
        print("\nresponse\n")
        print(tool_outcome)
        return tool_outcome
