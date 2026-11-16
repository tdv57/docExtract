from typing import Annotated

from fastapi import Depends

from docextract.core.config import Settings, get_settings
from docextract.core.llm_client import get_llm_provider, get_llm_resume_provider
from docextract.llm.provider import LlmProvider

SettingsDep = Annotated[Settings, Depends(get_settings)]
LlmProviderDep = Annotated[LlmProvider, Depends(get_llm_provider)]
LlmResumeProviderDep = Annotated[LlmProvider, Depends(get_llm_resume_provider)]
