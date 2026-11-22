from pydantic import BaseModel

from docextract.llm.types import TextMessage


class ContextResponse(BaseModel):
    messages: list[TextMessage]
    resume: str
    message_removed: int
