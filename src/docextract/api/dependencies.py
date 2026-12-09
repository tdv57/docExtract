from typing import Annotated, Any

from fastapi import Depends

from docextract.core.config import Settings, get_settings
from docextract.core.llm_client import get_llm_provider, get_llm_resume_provider
from docextract.llm.provider import LlmProvider
from docextract.tools.tool_registry import TOOL_REGISTRY
from docextract.tools.types import Tool


def get_tool_registry() -> list[Tool[Any]]:
    return TOOL_REGISTRY


SettingsDep = Annotated[Settings, Depends(get_settings)]
LlmProviderDep = Annotated[LlmProvider, Depends(get_llm_provider)]
LlmResumeProviderDep = Annotated[LlmProvider, Depends(get_llm_resume_provider)]
ToolRegistryDep = Annotated[list[Tool[Any]], Depends(get_tool_registry)]
