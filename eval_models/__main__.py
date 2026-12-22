import argparse
import asyncio
import logging
import sys
from pathlib import Path
from typing import get_args

from docextract.core.config.settings import get_settings
from docextract.core.llm_client import get_llm_client
from docextract.llm.openai_provider import OpenAIProvider
from docextract.observability.clock import utc_now
from docextract.prompts.prompt_reference import ASSISTANT_EMPLOI_PROMPT
from docextract.tools.tool_registry import TOOL_REGISTRY
from eval_models.comparison import ModelComparisonReport, compare_sample
from eval_models.dataset import DatasetName, load_dataset
from eval_models.judge import build_ask_judge
from eval_models.measured_turn import MeasuredAgent
from eval_models.prompts import MODEL_JUDGE_PROMPT

logger = logging.getLogger("eval_models")

RESULTS_DIR = Path(__file__).parent / "results"
FIRST_MODEL = "openai/gpt-6-luna"
SECOND_MODEL = "meta/muse-ember-1.1"
JUDGE_MODEL = "xiaomi/mimo-v2.6-pro"


async def main(dataset_name: DatasetName) -> None:
    dataset = load_dataset(dataset_name)
    max_agent_iterations = get_settings().llm.max_agent_iterations
    report = ModelComparisonReport(
        created_at=utc_now(),
        dataset=dataset_name,
        first_model=FIRST_MODEL,
        second_model=SECOND_MODEL,
        judge_model=JUDGE_MODEL,
        agent_prompt_name=ASSISTANT_EMPLOI_PROMPT.name,
        judge_prompt_name=MODEL_JUDGE_PROMPT.name,
        comparisons=[],
    )
    async with get_llm_client() as client:
        client_without_retry = client.with_options(max_retries=0)
        first_agent = MeasuredAgent(FIRST_MODEL, OpenAIProvider(client_without_retry, FIRST_MODEL))
        second_agent = MeasuredAgent(SECOND_MODEL, OpenAIProvider(client_without_retry, SECOND_MODEL))
        ask_judge = build_ask_judge(client, JUDGE_MODEL)
        for number, sample in enumerate(dataset.samples, start=1):
            logger.info("Sample %d/%d : %s", number, len(dataset.samples), sample.name)
            comparison = await compare_sample(
                first_agent, second_agent, ask_judge, sample, dataset.metrics, TOOL_REGISTRY, max_agent_iterations
            )
            report.comparisons.append(comparison)
            path = _save_report(report, RESULTS_DIR)
            winners = {judgement.metric: judgement.winner for judgement in comparison.judgements}
            logger.info("%s : %s", sample.name, winners)
            logger.info("Rapport enregistré : %s", path)


def _setup_logging(level: str) -> None:
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", stream=sys.stdout)
    for name in ("eval_models", "docextract"):
        logging.getLogger(name).setLevel(level)


def _save_report(report: ModelComparisonReport, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{report.dataset}_{report.created_at:%Y%m%dT%H%M%SZ}.json"
    path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=get_args(DatasetName))
    args = parser.parse_args()
    _setup_logging(get_settings().logging.log_level)
    asyncio.run(main(args.dataset))
