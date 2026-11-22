from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from docextract.models.job_posting import JobPosting


class TextReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["text"] = "text"
    reply: str


class JobPostingReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["job_posting"] = "job_posting"
    job_posting: JobPosting


class ToolErrorReply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["error"] = "error"
    llm_error: str
    user_error: str
    tool_call_id: str
    tool_call_name: str


ToolOutcome = Annotated[JobPostingReply | TextReply | ToolErrorReply, Field(discriminator="type")]
