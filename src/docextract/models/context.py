from pydantic import BaseModel

from docextract.llm.types import Message


class ContextResponse(BaseModel):
    messages: list[Message]
    resume: str
    message_removed: int
