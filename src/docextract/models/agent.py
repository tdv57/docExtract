from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from docextract.llm.types import Message
from docextract.models.job_posting import JobPosting


class ReplyModel(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_serialization_defaults_required=True)


class TextReply(ReplyModel):
    type: Literal["text"] = "text"
    reply: str


class JobPostingReply(ReplyModel):
    type: Literal["job_posting"] = "job_posting"
    content: JobPosting


class ToolErrorReply(ReplyModel):
    type: Literal["error"] = "error"
    llm_error: str
    user_error: str
    tool_call_id: str
    tool_call_name: str


ToolSuccessReply = Annotated[JobPostingReply, Field(discriminator="type")]
ToolOutcome = Annotated[ToolSuccessReply | TextReply | ToolErrorReply, Field(discriminator="type")]


@dataclass(frozen=True)
class AgentTurnResult:
    outcomes: list[ToolSuccessReply | TextReply]
    messages: list[Message]
