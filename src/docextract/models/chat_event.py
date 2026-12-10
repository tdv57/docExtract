from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, WithJsonSchema

from docextract.enums.chat_message_type_enum import ChatMessageTypeEnum
from docextract.models.agent import ToolSuccessReply
from docextract.tools.tool_registry import TOOL_REGISTRY

ToolName = Annotated[
    str,
    Field(min_length=1),
    WithJsonSchema(
        {
            "type": "string",
            "enum": sorted(tool.tool_definition.name for tool in TOOL_REGISTRY),
            "title": "ToolName",
        }
    ),
]


class ToolIdentifier(BaseModel):
    id: str = Field(min_length=1)
    name: ToolName


class ChatEventDataModel(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)


class TextDelta(ChatEventDataModel):
    type: Literal[ChatMessageTypeEnum.TEXT_DELTA] = ChatMessageTypeEnum.TEXT_DELTA
    text: str


class Done(ChatEventDataModel):
    type: Literal[ChatMessageTypeEnum.DONE] = ChatMessageTypeEnum.DONE


class Error(ChatEventDataModel):
    type: Literal[ChatMessageTypeEnum.ERROR] = ChatMessageTypeEnum.ERROR
    message: str


class ContextEvent(ChatEventDataModel):
    type: Literal[ChatMessageTypeEnum.CONTEXT] = ChatMessageTypeEnum.CONTEXT
    message: str


class ToolCallEvent(ChatEventDataModel):
    type: Literal[ChatMessageTypeEnum.TOOL_CALL] = ChatMessageTypeEnum.TOOL_CALL
    tool_calls: list[ToolIdentifier] = Field(min_length=1)


class ToolResultSuccessEvent(ChatEventDataModel):
    type: Literal[ChatMessageTypeEnum.TOOL_RESULT] = ChatMessageTypeEnum.TOOL_RESULT
    success: Literal[True] = True
    tool_identifier: ToolIdentifier
    tool_reply: ToolSuccessReply


class ToolResultErrorEvent(ChatEventDataModel):
    type: Literal[ChatMessageTypeEnum.TOOL_RESULT] = ChatMessageTypeEnum.TOOL_RESULT
    success: Literal[False] = False
    tool_identifier: ToolIdentifier
    message: str


type ToolResultEvent = Annotated[ToolResultErrorEvent | ToolResultSuccessEvent, Field(discriminator="success")]

ChatEventData = Annotated[
    TextDelta | Done | Error | ContextEvent | ToolResultEvent | ToolCallEvent, Field(discriminator="type")
]
