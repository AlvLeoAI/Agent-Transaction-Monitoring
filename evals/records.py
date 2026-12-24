"""What a live run writes: its configuration and one JSONL line per assessment."""

from collections.abc import Iterable, Iterator, Mapping
from importlib import metadata
from pathlib import Path
from types import MappingProxyType
from typing import Annotated, Final

from pydantic import Field, StrictInt, StringConstraints

from agent_transaction_monitoring.assessment import ModelAssessment
from agent_transaction_monitoring.domain import FrozenModel, Identifier
from agent_transaction_monitoring.prompts import Sha256Hex
from agent_transaction_monitoring.settings import Effort
from evals.generators import Split
from evals.hypotheses import HypothesesRef
from evals.seeds import SeedId

CONFIG_FILENAME: Final = "config.json"
REPORT_FILENAME: Final = "report.md"

PositiveInt = Annotated[StrictInt, Field(gt=0)]
NonNegativeInt = Annotated[StrictInt, Field(ge=0)]


def run_filename(run: int) -> str:
    return f"run-{run}.jsonl"


VersionText = Annotated[str, StringConstraints(min_length=1, pattern=r"^\S+$")]


class DependencyVersions(FrozenModel):
    """Installed versions of the packages a run's calls and validation go through."""

    anthropic: VersionText
    pydantic: VersionText
    pydantic_core: VersionText
    pydantic_settings: VersionText


# Field name to distribution name, in the order the report header lists them.
DEPENDENCY_DISTRIBUTIONS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "anthropic": "anthropic",
        "pydantic": "pydantic",
        "pydantic_core": "pydantic-core",
        "pydantic_settings": "pydantic-settings",
    }
)


def installed_dependencies() -> DependencyVersions:
    """What is installed where the runner runs, read from each distribution's metadata."""
    return DependencyVersions.model_validate(
        {field: metadata.version(name) for field, name in DEPENDENCY_DISTRIBUTIONS.items()}
    )


class RunConfig(FrozenModel):
    """Everything needed to reproduce a run; the report header shows all of it."""

    prompt_version: str
    prompt_sha256: Sha256Hex
    model: str
    effort: Effort
    max_tokens: PositiveInt
    runs: PositiveInt
    split: Split
    dataset_sha256: Sha256Hex
    dataset_seed: str
    variant_count: PositiveInt
    planned_calls: PositiveInt
    max_cost_micro_usd: NonNegativeInt
    hypotheses: HypothesesRef  # the pre-registered document this run tests
    # None only in runs recorded before the runner wrote it (Experiments 1 and 2), whose
    # config.json is kept exactly as recorded.
    dependencies: DependencyVersions | None = None


class RunOutcome(FrozenModel):
    completed_calls: NonNegativeInt
    total_cost_micro_usd: NonNegativeInt
    stopped_early: str | None  # why the run stopped before every planned call, if it did


class RunSummary(FrozenModel):
    """The contents of ``config.json``."""

    config: RunConfig
    outcome: RunOutcome


class EvalRecord(FrozenModel):
    """One assessment of one variant in one run (runs are numbered from 1)."""

    variant_id: Identifier
    seed_id: SeedId
    split: Split
    run: PositiveInt
    assessment: ModelAssessment


def append_record(path: Path, record: EvalRecord) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(record.model_dump_json() + "\n")


def read_records(paths: Iterable[Path]) -> Iterator[EvalRecord]:
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                yield EvalRecord.model_validate_json(line)
