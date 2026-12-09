from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel

from docextract.llm.types import ToolDefinition
from docextract.models.agent import ToolSuccessReply


class ToolReplyFactory[T: BaseModel](Protocol):
    def __call__(self, *, content: T) -> ToolSuccessReply: ...


@dataclass(frozen=True)
class Tool[T: BaseModel]:
    tool_definition: ToolDefinition
    func: Callable[[str], T]
    tool_reply: ToolReplyFactory[T]
