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


class ContextEvent(BaseModel):
    type: Literal[ChatMessageTypeEnum.CONTEXT] = ChatMessageTypeEnum.CONTEXT
    message: str


ChatEventData = Annotated[TextDelta | Done | Error | ContextEvent, Field(discriminator="type")]
