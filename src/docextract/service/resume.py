"""
Doit préparer le texte à résumer et faire l'appel au llm avec le system prompt
"""

import logging
from xml.sax.saxutils import escape

from docextract.llm.provider import LlmProvider
from docextract.llm.types import Message, TextMessage
from docextract.mapper import map_system_prompt
from docextract.mapper.resume import map_message_to_xml_format
from docextract.prompts.prompt_reference import ASSISTANT_RESUME_PROMPT

NO_RESUME = "Aucun contenu à résumer"

logger = logging.getLogger(__name__)


async def resume_messages(
    resume_message: TextMessage | None,
    message_to_resume: list[Message],
    max_tokens: int,
    llm_resume_provider: LlmProvider,
) -> str:
    if len(message_to_resume) == 0 and resume_message is None:
        return ""

    else:
        xml_resume_message = None
        if resume_message is not None:
            xml_resume_message = f"<RESUME>{escape(resume_message['content'])}</RESUME>"
        system_message = map_system_prompt(
            ASSISTANT_RESUME_PROMPT.path, ASSISTANT_RESUME_PROMPT.version, max_tokens=str(max_tokens)
        )
        message_stringified = "\n".join(map_message_to_xml_format(message) for message in message_to_resume)
        message_stringified = (
            xml_resume_message + "\n" + message_stringified if xml_resume_message is not None else message_stringified
        )
        assistant_message = await llm_resume_provider.complete(
            [system_message, TextMessage(role="user", content=message_stringified)]
        )
        if assistant_message.text.strip().rstrip(".") == NO_RESUME:
            return ""
        logger.debug("Nouveau résumé créé, compte rendu de l'usage:\n\n%s", assistant_message)
        return assistant_message.text
