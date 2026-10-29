from functools import lru_cache
from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).parent


@lru_cache
def _load_template(name: str, version: str) -> Template:
    path = PROMPTS_DIR / name / f"system_{version}.md"
    return Template(path.read_text(encoding="utf-8").strip())


def load_prompt(path: str, version: str, **args: str) -> str:
    return _load_template(path, version).substitute({**args})
