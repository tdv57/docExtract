from pydantic import BaseModel, SecretStr


class LlmSettings(BaseModel):
    openrouter_api_key: SecretStr
    open_ai_base_url: str
    type_safe_base_url: str
    model: str = "openai/gpt-6-luna"
    type_safe_model: str = "typesafe/jev-1.13"
