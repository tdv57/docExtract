from dataclasses import dataclass


@dataclass(frozen=True)
class PromptReference:
    path: str
    version: str

    @property
    def name(self) -> str:
        return f"{self.path}/{self.version}"


ASSISTANT_EMPLOI_PROMPT = PromptReference("assistant_emploi", "v2")
ASSISTANT_RESUME_PROMPT = PromptReference("assistant_resume", "v3")
