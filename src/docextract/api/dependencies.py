from typing import Annotated

from fastapi import Depends
from openai import AsyncOpenAI

from docextract.core import get_llm_client
from docextract.core.config import Settings, get_settings

AsyncOpenAIDep = Annotated[AsyncOpenAI, Depends(get_llm_client)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
