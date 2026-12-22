from pathlib import Path

from docextract.prompts.prompt_reference import PromptReference

PROMPTS_DIR = Path(__file__).parent
MODEL_JUDGE_PROMPT = PromptReference("model_judge", "v2")


def load_eval_prompt(prompt: PromptReference) -> str:
    path = PROMPTS_DIR / prompt.path / f"system_{prompt.version}.md"
    return path.read_text(encoding="utf-8").strip()
