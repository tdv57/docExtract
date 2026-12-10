import json
from pathlib import Path

from pydantic import TypeAdapter

from docextract.models.chat_event import ChatEventData, ToolIdentifier
from docextract.tools.tool_registry import TOOL_REGISTRY

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "docs" / "chat_event_data.json"


def test_ChatEventData_contract_hasnt_change():  # noqa: N802
    expected = json.loads(CONTRACT.read_text(encoding="utf-8"))
    assert TypeAdapter(ChatEventData).json_schema(mode="serialization") == expected, (
        "Le contrat dans docs/chat_event_data.json a changé. "
        "Il faut réécrire le contrat\n"
        "schema = TypeAdapter(ChatEventData).json_schema(mode='serialization')\n"
        "CONTRACT.write_text(\n"
        "json.dumps(schema, indent=2, ensure_ascii=False) + '\\n','\n"
        "encoding='utf-8',\n"
        ")\n"
    )


def test_tool_name_schema_lists_registry_tool_names():
    name_schema = ToolIdentifier.model_json_schema(mode="serialization")["properties"]["name"]
    assert name_schema == {
        "type": "string",
        "enum": sorted(tool.tool_definition.name for tool in TOOL_REGISTRY),
        "title": "ToolName",
    }
