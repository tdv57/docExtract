"""
Doit préparer le texte à résumer et faire l'appel au llm avec le system prompt
"""

import json
from dataclasses import asdict

from docextract.llm.provider import LlmProvider
from docextract.llm.types import Message, TextMessage
from docextract.mapper import map_system_prompt

NO_RESUME = "Aucun contenu à résumer"


async def resume_messages(message_to_resume: list[Message], max_tokens: int, llm_resume_provider: LlmProvider) -> str:
    if len(message_to_resume) == 0:
        return ""
    else:
        system_message = map_system_prompt("assistant_resume", "v1", max_tokens=str(max_tokens))
        message_stringified = json.dumps([system_message, *message_to_resume], default=asdict, ensure_ascii=False)
        assistant_message = await llm_resume_provider.complete([TextMessage(role="user", content=message_stringified)])
        if assistant_message.text.strip().rstrip(".") == NO_RESUME:
            return ""
        return assistant_message.text
