from pydantic import BaseModel, Field


class DebugSettings(BaseModel):
    enabled: bool = Field(
        description="""Enregistre les échanges avec le LLM et les expose au front, à ne pas activer en production""",
        default=False,
    )
    journal_ttl_minutes: int = Field(
        description="""Durée en minutes sans activité après laquelle le journal d'une conversation est supprimé""",
        ge=1,
        default=60,
    )
