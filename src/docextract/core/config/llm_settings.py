from pydantic import BaseModel, Field, SecretStr


class LlmSettings(BaseModel):
    openrouter_api_key: SecretStr
    open_ai_base_url: str
    type_safe_base_url: str
    model: str = "openai/gpt-6-luna"
    type_safe_model: str = "typesafe/jev-1.13"
    max_context_tokens: int = Field(
        description="""Nombre maximum de token dans une conversation""", ge=10, le=100_000, default=1000
    )
    threshold_max_context_tokens: float = Field(
        description="""Pourcentage du maximum de token auquel on va lorsque le max est rencontré""",
        ge=0,
        le=1,
        default=0.6,
    )
