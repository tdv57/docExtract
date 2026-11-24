import json
from dataclasses import asdict
from typing import assert_never
from xml.sax.saxutils import escape, quoteattr

from docextract.llm.types import Message


def map_message_to_xml_format(message: Message) -> str:
    if message["role"] == "user":
        return f"<UTILISATEUR>\n{escape(message['content'])}\n</UTILISATEUR>"
    elif message["role"] == "assistant":
        return f"<ASSISTANT>\n{escape(message['content'])}\n</ASSISTANT>"
    elif message["role"] == "system":
        raise ValueError("Role not supported")
    elif message["role"] == "tool":
        return (
            f"<RESULTAT_OUTIL id={quoteattr(message['tool_call_id'])}>\n{escape(message['content'])}\n</RESULTAT_OUTIL>"
        )
    elif message["role"] == "assistant_tool_calls":
        return (
            f"<APPEL_OUTIL>{escape(json.dumps([asdict(tc) for tc in message['tool_calls']], ensure_ascii=False))}"
            "</APPEL_OUTIL>"
        )
    else:
        assert_never(message)
