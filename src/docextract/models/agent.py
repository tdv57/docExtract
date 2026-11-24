from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from docextract.llm.types import Message
from docextract.models.job_posting import JobPosting


class TextReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["text"] = "text"
    reply: str


class ToolSuccessReply[T: BaseModel](BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: T


class JobPostingReply(ToolSuccessReply[JobPosting]):
    type: Literal["job_posting"] = "job_posting"


class ToolErrorReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["error"] = "error"
    llm_error: str
    user_error: str
    tool_call_id: str
    tool_call_name: str


ToolOutcome = Annotated[JobPostingReply | TextReply | ToolErrorReply, Field(discriminator="type")]


@dataclass(frozen=True)
class AgentTurnResult:
    outcomes: list[ToolSuccessReply[Any] | TextReply]
    messages: list[Message]
