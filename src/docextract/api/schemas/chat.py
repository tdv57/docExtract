
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from docextract.enums.chat_message_type_enum import ChatMessageTypeEnum


class TextDelta(BaseModel):
    type: Literal[ChatMessageTypeEnum.TEXT_DELTA] = ChatMessageTypeEnum.TEXT_DELTA
    text: str


class Done(BaseModel):
    type: Literal[ChatMessageTypeEnum.DONE] = ChatMessageTypeEnum.DONE


class Error(BaseModel):
    type: Literal[ChatMessageTypeEnum.ERROR] = ChatMessageTypeEnum.ERROR
    message: str


ChatEventData = Annotated[TextDelta | Done | Error, Field(discriminator="type")]

class ChatRequest(BaseModel):
    conversation_id: str
    message: str = Field(min_length=1, description="Message de l'utilisateur")
