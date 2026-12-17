from functools import lru_cache

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from docextract.core.config.debug_settings import DebugSettings
from docextract.core.config.llm_settings import LlmSettings
from docextract.core.config.logging_settings import LoggingSettings


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_nested_delimiter="__", extra="ignore")

    llm: LlmSettings
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    debug: DebugSettings = Field(default_factory=DebugSettings)


def _format_validation_error(validation_error: ValidationError) -> str:
    lines = ["Le fichier .env (voir .env.example) comporte des erreurs : "]
    for error in validation_error.errors():
        env_name = "__".join(str(part) for part in error["loc"]).upper()
        lines.append(f" - {env_name}: {error['msg']}")
    return "\n".join(lines)


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as err:
        raise RuntimeError(_format_validation_error(err)) from err
