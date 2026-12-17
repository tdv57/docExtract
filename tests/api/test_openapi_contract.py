import json
from pathlib import Path

from docextract.main import app

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "docs" / "openapi.json"


def test_openapi_contract_hasnt_change():
    expected = json.loads(CONTRACT.read_text(encoding="utf-8"))
    assert app.openapi() == expected, (
        "Le contrat dans docs/openapi.json a changé. "
        "Il faut réécrire le contrat\n"
        'uv run python -c "import json; from docextract.main import app; '
        'print(json.dumps(app.openapi(), indent=2, ensure_ascii=False))" > docs/openapi.json\n'
    )
