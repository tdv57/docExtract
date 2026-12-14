from pydantic import BaseModel, Field


class DebugSettings(BaseModel):
    journal_ttl_minutes: int = Field(
        description="""Durée en minutes sans activité après laquelle le journal d'une conversation est supprimé""",
        ge=1,
        default=60,
    )
