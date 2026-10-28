from typing import Annotated

from fastapi import Depends
from src.docextract.core.config.llm_settings import LlmSettings
from src.docextract.core.config.settings import Settings, get_settings

SettingsDep = Annotated[Settings, Depends(get_settings)]

__all__ = ["get_settings", "Settings", "LlmSettings", "SettingsDep"]
