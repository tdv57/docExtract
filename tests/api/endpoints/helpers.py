from tests.llm.fake_provider import FakeProvider

from docextract.core.llm_client import get_base_llm_provider, get_base_llm_resume_provider
from docextract.main import app


def use_fake_llm_provider(fake_provider: FakeProvider, fake_resume_provider: FakeProvider) -> None:
    app.dependency_overrides[get_base_llm_provider] = lambda: fake_provider
    app.dependency_overrides[get_base_llm_resume_provider] = lambda: fake_resume_provider
