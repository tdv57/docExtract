from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel

from docextract.llm.types import ToolDefinition
from docextract.models.agent import ToolSuccessReply


@dataclass(frozen=True)
class Tool[T: BaseModel]:
    tool_definition: ToolDefinition
    func: Callable[[str], T]
    tool_reply: type[ToolSuccessReply[T]]
