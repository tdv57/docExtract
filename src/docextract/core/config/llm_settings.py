from pydantic import BaseModel, Field, SecretStr


class LlmSettings(BaseModel):
    openrouter_api_key: SecretStr
    open_ai_base_url: str
    type_safe_base_url: str
    model: str = "openai/gpt-6-luna"
    resume_model: str = "z-ai/glm-5.3-flash"
    type_safe_model: str = "typesafe/jev-1.13"
    max_context_tokens: int = Field(
        description="""Nombre maximum de token dans une conversation""", ge=1_000, le=1_000_000, default=10_000
    )
    recent_messages_target_ratio: float = Field(
        description="""Pourcentage du nombre de token max alloué pour les derniers messages auquel on doit revenir""",
        ge=0,
        le=1,
        default=0.6,
    )
    summary_target_ratio: float = Field(
        description="""Pourcentage du nombre de token max alloué pour le résumé auquel on doit revenir""",
        ge=0,
        le=1,
        default=0.3,
    )
    encoding_name: str = "o200k_base"
    max_tool_attempt: int = Field(
        description="""Nombre de tour maximum pour corriger des erreurs dans l'appel d'outil""", ge=1, default=2
    )
