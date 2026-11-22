"""
Doit préparer le texte à résumer et faire l'appel au llm avec le system prompt
"""

from docextract.llm.provider import LlmProvider
from docextract.llm.types import TextMessage
from docextract.mapper import map_system_prompt

NO_RESUME = "Aucun contenu à résumer"


async def resume_messages(
    message_to_resume: list[TextMessage], max_tokens: int, llm_resume_provider: LlmProvider
) -> str:
    if len(message_to_resume) == 0:
        return ""
    else:
        system_message = map_system_prompt("assistant_resume", "v1", max_tokens=str(max_tokens))
        assistant_message = await llm_resume_provider.complete([system_message, *message_to_resume])
        if assistant_message.text.strip().rstrip(".") == NO_RESUME:
            return ""
        return assistant_message.text
