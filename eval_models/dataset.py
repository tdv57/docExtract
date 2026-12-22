from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import TypeAdapter

from docextract.llm.types import Message

DATASETS_DIR = Path(__file__).parent

DatasetName = Literal["extract_job_posting"]


@dataclass(frozen=True)
class Sample:
    name: str
    messages: list[Message]


@dataclass(frozen=True)
class Metric:
    name: str
    instructions: str


@dataclass(frozen=True)
class Dataset:
    samples: list[Sample]
    metrics: list[Metric]


def load_dataset(name: DatasetName, datasets_dir: Path = DATASETS_DIR) -> Dataset:
    directory = datasets_dir / name
    samples = [_load_sample(path) for path in sorted((directory / "samples").glob("*.json"))]
    metrics = [
        Metric(name=path.stem, instructions=path.read_text(encoding="utf-8").strip())
        for path in sorted((directory / "metrics").glob("*.md"))
    ]
    if not samples or not metrics:
        raise ValueError(f"{directory} doit contenir au moins un sample .json et une métrique .md")
    return Dataset(samples=samples, metrics=metrics)


def _load_sample(path: Path) -> Sample:
    messages = TypeAdapter(list[Message]).validate_json(path.read_bytes())
    if not messages or messages[-1]["role"] != "user":
        raise ValueError(f"{path.name} : le dernier message doit avoir le rôle user")
    if any(message["role"] == "system" for message in messages):
        raise ValueError(f"{path.name} : le system prompt est ajouté par le script, il ne doit pas être dans le sample")
    return Sample(name=path.stem, messages=messages)
