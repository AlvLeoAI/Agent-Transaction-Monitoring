"""The live runner, driven offline by a fake client: plan, confirmation, cost cap, outputs.

No test here makes a network call (conftest blocks sockets), and every run writes to a
temporary directory.
"""

import contextlib
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import anthropic
import pydantic
import pydantic_core
import pydantic_settings
import pytest
from anthropic.types import Message
from pydantic import ValidationError

from agent_transaction_monitoring.assessment import ModelAssessment
from agent_transaction_monitoring.domain import AssessmentContext, Transaction
from agent_transaction_monitoring.llm_client import ClassifierRequest
from agent_transaction_monitoring.pipeline import monitor_transaction
from agent_transaction_monitoring.prompts import PromptIntegrityError, load_classifier_prompt
from agent_transaction_monitoring.settings import Settings
from evals import run as runner
from evals.generators import Split, build_dataset
from evals.hypotheses import DEFAULT_HYPOTHESES, HypothesesError, HypothesesRef
from evals.records import (
    CONFIG_FILENAME,
    REPORT_FILENAME,
    DependencyVersions,
    RunSummary,
    installed_dependencies,
    read_records,
)
from evals.report import report_for_directory
from evals.run import call_inputs, estimate, main
from evals.seeds import load_seeds

from support import VALID_OUTPUT, FakeMessagesClient, fixed_clock, make_message, valid_message

SEED_LIST = load_seeds()
SEEDS = {s.seed_id: s for s in SEED_LIST}
DATASET = build_dataset(SEED_LIST)
COST_PER_CALL = 200  # valid_message(): 1000 input + 200 output tokens on Haiku 5.5
RUN_DIR_NAME = "20260310T120000Z-v2-holdout"  # fixed_clock


class ClientFactory:
    """Builds one fake client and remembers it, so tests can count its requests."""

    def __init__(self) -> None:
        self.client = FakeMessagesClient(valid_message())
        self.settings: list[Settings] = []

    def __call__(self, settings: Settings) -> FakeMessagesClient:
        self.settings.append(settings)
        return self.client


def refuse_to_build(_settings: Settings) -> FakeMessagesClient:
    raise AssertionError("a client was built without --confirm")


HYPOTHESES = HypothesesRef(
    path="docs/eval/experiment-hypotheses.md",
    commit="9712ab5a145f71f7d86db940e9960e551d3f00a2",
    committed_at=datetime(2026, 12, 8, 17, 46, 51, tzinfo=UTC),
    experiment="1",
)


def committed_hypotheses(path: Path, experiment: str) -> HypothesesRef:
    """Stands in for git, so these tests do not depend on the checkout's state."""
    assert (path, experiment) == (DEFAULT_HYPOTHESES, "1")
    return HYPOTHESES


def run_main(
    tmp_path: Path,
    *args: str,
    factory: Any = None,
    hypotheses: Any = None,
    experiment: str | None = "1",
    dependencies: Any = None,
) -> int:
    named = ["--experiment", experiment] if experiment is not None else []
    argv = ["--output-dir", str(tmp_path / "runs"), *named, *args]
    return main(
        argv,
        client_factory=factory or refuse_to_build,
        clock=fixed_clock,
        hypotheses=hypotheses or committed_hypotheses,
        dependencies=dependencies or installed_dependencies,
    )


def run_dir(tmp_path: Path) -> Path:
    (only,) = (tmp_path / "runs").iterdir()
    return only


# --- Plan and confirmation ----------------------------------------------------------------


def test_without_confirm_it_prints_the_plan_and_makes_no_calls(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = run_main(tmp_path, "--prompt", "v2", "--split", "dev", "--runs", "3")
    out = capsys.readouterr().out
    assert code == 2
    assert "120 variants x 3 runs = 360 calls" in out
    assert "estimated cost: about" in out and "worst case" in out
    assert "no calls made: pass --confirm to run" in out
    assert (
        "hypotheses: experiment 1 in docs/eval/experiment-hypotheses.md at commit 9712ab5a145f"
        in out
    )
    assert not (tmp_path / "runs").exists()


def test_it_refuses_to_run_without_committed_hypotheses(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def uncommitted(path: Path, experiment: str) -> HypothesesRef:
        raise HypothesesError(f"hypotheses document {path} has uncommitted changes")

    code = run_main(tmp_path, "--prompt", "v2", "--confirm", hypotheses=uncommitted)
    assert code == 1
    assert "refusing to run: hypotheses document" in capsys.readouterr().out
    assert not (tmp_path / "runs").exists()


def test_the_hypotheses_and_experiment_flags_reach_the_resolver(tmp_path: Path) -> None:
    seen: list[tuple[Path, str]] = []

    def record(path: Path, experiment: str) -> HypothesesRef:
        seen.append((path, experiment))
        return HYPOTHESES

    run_main(
        tmp_path,
        "--prompt",
        "v2",
        "--hypotheses",
        "docs/other.md",
        hypotheses=record,
        experiment="2",
    )
    assert seen == [(Path("docs/other.md"), "2")]


def test_the_experiment_flag_is_required(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Audit Phase 2a, A2: a run must say which experiment's hypotheses it tests.
    with pytest.raises(SystemExit) as exc:
        run_main(tmp_path, "--prompt", "v2", experiment=None)
    assert exc.value.code == 2
    assert "--experiment" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()


EXPERIMENT_1_RUNS = ("20261208T175142Z-v1-dev", "20261208T175144Z-v2-dev")


@pytest.mark.parametrize("name", EXPERIMENT_1_RUNS)
def test_experiment_1_keeps_its_recorded_citation(name: str) -> None:
    # Recorded before --experiment existed: no id, the same commit, the same report.
    directory = runner.DEFAULT_OUTPUT_DIR / name
    summary = RunSummary.model_validate_json((directory / CONFIG_FILENAME).read_bytes())
    assert summary.config.hypotheses == HYPOTHESES.model_copy(update={"experiment": None})
    report = (directory / REPORT_FILENAME).read_text(encoding="utf-8")
    assert report_for_directory(directory) == report
    assert "| experiment |" not in report
    assert summary.config.dependencies is None  # recorded before the runner wrote them
    assert "| anthropic version |" not in report


EXPERIMENT_2_RUN = "20261210T135815Z-v3-dev"


def test_experiment_2_keeps_its_recorded_citation_and_report() -> None:
    # Cites the pre-run amendment commit, used v3 as it ships, and rebuilds the same report.
    directory = runner.DEFAULT_OUTPUT_DIR / EXPERIMENT_2_RUN
    summary = RunSummary.model_validate_json((directory / CONFIG_FILENAME).read_bytes())
    experiment_1 = RunSummary.model_validate_json(
        (runner.DEFAULT_OUTPUT_DIR / EXPERIMENT_1_RUNS[0] / CONFIG_FILENAME).read_bytes()
    )
    assert summary.config.hypotheses.experiment == "2"
    assert summary.config.hypotheses.commit == "3928469f02421c674754e775202e4f3617181d26"
    assert summary.config.prompt_version == "v3"
    assert (
        summary.config.prompt_sha256 == load_classifier_prompt(Settings().prompts_dir, "v3").sha256
    )
    assert summary.config.dataset_sha256 == experiment_1.config.dataset_sha256
    report = (directory / REPORT_FILENAME).read_text(encoding="utf-8")
    assert report_for_directory(directory) == report
    assert "| experiment | 2 |" in report
    assert summary.config.dependencies is None  # recorded before the runner wrote them
    assert "| anthropic version |" not in report


EXPERIMENT_3_RUNS = {"v2": "20261225T163105Z-v2-dev", "v4": "20261225T163105Z-v4-dev"}


@pytest.mark.parametrize(("version", "name"), EXPERIMENT_3_RUNS.items())
def test_experiment_3_keeps_its_recorded_citation_versions_and_report(
    version: str, name: str
) -> None:
    # Cites the pre-registration commit, used the prompt as it ships, recorded the installed
    # versions the section states, completed every call and rebuilds the same report.
    directory = runner.DEFAULT_OUTPUT_DIR / name
    summary = RunSummary.model_validate_json((directory / CONFIG_FILENAME).read_bytes())
    experiment_1 = RunSummary.model_validate_json(
        (runner.DEFAULT_OUTPUT_DIR / EXPERIMENT_1_RUNS[0] / CONFIG_FILENAME).read_bytes()
    )
    config = summary.config
    assert config.hypotheses.experiment == "3"
    assert config.hypotheses.commit == "dab2a0c00828c80262ae017ee7b376d7f915495c"
    assert config.prompt_version == version
    assert config.prompt_sha256 == load_classifier_prompt(Settings().prompts_dir, version).sha256
    assert config.dataset_sha256 == experiment_1.config.dataset_sha256
    assert config.dependencies == DependencyVersions(
        anthropic="2.16.0", pydantic="2.14.4", pydantic_core="2.50.5", pydantic_settings="2.16.4"
    )
    assert summary.outcome.completed_calls == config.planned_calls == 360
    assert summary.outcome.stopped_early is None
    report = (directory / REPORT_FILENAME).read_text(encoding="utf-8")
    assert report_for_directory(directory) == report
    assert "| experiment | 3 |" in report
    assert "| anthropic version | 2.16.0 |" in report
    assert "| pydantic-core version | 2.50.5 |" in report


# --- Thinking block count and thinking tokens -------------------------------------------------

COMMITTED_RUNS = (*EXPERIMENT_1_RUNS, EXPERIMENT_2_RUN, *EXPERIMENT_3_RUNS.values())


@pytest.mark.parametrize("name", COMMITTED_RUNS)
def test_runs_recorded_before_the_thinking_fields_load_and_rebuild(name: str) -> None:
    # Experiments 1 to 3 predate both fields: their JSONL has neither, every record still
    # loads with both missing (not 0), and the report rebuilds byte for byte.
    directory = runner.DEFAULT_OUTPUT_DIR / name
    paths = sorted(directory.glob("run-*.jsonl"))
    assert len(paths) == 3
    text = "".join(p.read_text(encoding="utf-8") for p in paths)
    assert "thinking_block_count" not in text
    assert "thinking_tokens" not in text
    records = list(read_records(paths))
    assert len(records) == 360
    assert {r.assessment.thinking_block_count for r in records} == {None}
    assert {r.assessment.thinking_tokens for r in records} == {None}
    assert report_for_directory(directory) == (directory / REPORT_FILENAME).read_text(
        encoding="utf-8"
    )


# Configuration: run directory, model, effort and the cost cap the owner approved.
EXPERIMENT_4_RUNS = {
    "A": ("20261226T040120Z-v4-dev", "claude-haiku-5-5", "low", 921_288),
    "B": ("20261226T041526Z-v4-dev", "claude-haiku-5-5", "medium", 921_288),
    "C": ("20261226T043830Z-v4-dev", "claude-sonnet-5-6", "medium", 10_000_000),
}


@pytest.mark.parametrize(
    ("name", "model", "effort", "cap"), EXPERIMENT_4_RUNS.values(), ids=list(EXPERIMENT_4_RUNS)
)
def test_experiment_4_keeps_its_recorded_citation_settings_and_report(
    name: str, model: str, effort: str, cap: int
) -> None:
    # Cites the pre-registration commit, used prompt v4 as it ships under the configuration's
    # settings, recorded the installed versions the section states, completed every call
    # under its cap and rebuilds the same report byte for byte.
    directory = runner.DEFAULT_OUTPUT_DIR / name
    summary = RunSummary.model_validate_json((directory / CONFIG_FILENAME).read_bytes())
    experiment_1 = RunSummary.model_validate_json(
        (runner.DEFAULT_OUTPUT_DIR / EXPERIMENT_1_RUNS[0] / CONFIG_FILENAME).read_bytes()
    )
    config = summary.config
    assert config.hypotheses.experiment == "4"
    assert config.hypotheses.commit == "b192d3a4462400e67c779099d5c1e9a1faa17ca3"
    assert (config.prompt_version, config.model, config.effort) == ("v4", model, effort)
    assert (config.max_tokens, config.runs, config.split) == (4096, 3, Split.DEV)
    assert config.max_cost_micro_usd == cap
    assert config.prompt_sha256 == load_classifier_prompt(Settings().prompts_dir, "v4").sha256
    assert config.dataset_sha256 == experiment_1.config.dataset_sha256
    assert config.dependencies == DependencyVersions(
        anthropic="2.16.0", pydantic="2.14.4", pydantic_core="2.50.5", pydantic_settings="2.16.4"
    )
    assert summary.outcome.completed_calls == config.planned_calls == 360
    assert summary.outcome.stopped_early is None
    assert summary.outcome.total_cost_micro_usd <= cap
    report = (directory / REPORT_FILENAME).read_text(encoding="utf-8")
    assert report_for_directory(directory) == report
    assert "| experiment | 4 |" in report
    assert "| anthropic version | 2.16.0 |" in report
    assert "| pydantic-core version | 2.50.5 |" in report


@pytest.mark.parametrize(
    ("name", "model", "effort", "cap"), EXPERIMENT_4_RUNS.values(), ids=list(EXPERIMENT_4_RUNS)
)
def test_experiment_4s_records_carry_the_thinking_fields_of_every_response(
    name: str, model: str, effort: str, cap: int
) -> None:
    # Unlike Experiments 1 to 3, every record has both counts: the API reported the thinking
    # tokens on all 360 responses and none was an API error. The model served is the one asked.
    directory = runner.DEFAULT_OUTPUT_DIR / name
    paths = sorted(directory.glob("run-*.jsonl"))
    assert len(paths) == 3
    records = list(read_records(paths))
    assert len(records) == 360
    assert all(r.assessment.thinking_block_count is not None for r in records)
    assert all(r.assessment.thinking_tokens is not None for r in records)
    assert {r.assessment.requested_model for r in records} == {model}
    assert {r.assessment.model for r in records} == {model}
    assert sum(r.assessment.cost_micro_usd for r in records) <= cap


@pytest.mark.parametrize("reported", [77, 0, None], ids=["reported", "zero", "not reported"])
def test_a_new_run_records_the_thinking_fields_of_every_response(
    tmp_path: Path, reported: int | None
) -> None:
    factory = ClientFactory()
    factory.client = FakeMessagesClient(
        make_message(json.dumps(VALID_OUTPUT), with_thinking=True, thinking_tokens=reported)
    )
    code = run_main(tmp_path, "--prompt", "v2", "--split", "holdout", "--confirm", factory=factory)
    assert code == 0
    out = run_dir(tmp_path)
    records = list(read_records([out / "run-1.jsonl"]))
    assert records
    assert {r.assessment.thinking_block_count for r in records} == {1}
    assert [r.assessment.thinking_tokens for r in records] == [reported] * len(records)
    line = json.loads((out / "run-1.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert line["assessment"]["thinking_block_count"] == 1
    # A count the API did not report is written as null, never as 0.
    assert "thinking_tokens" in line["assessment"]
    assert line["assessment"]["thinking_tokens"] == reported
    assert report_for_directory(out) == (out / REPORT_FILENAME).read_text(encoding="utf-8")


# --- Installed dependency versions --------------------------------------------------------

PINNED = DependencyVersions(
    anthropic="9.1.0", pydantic="9.2.0", pydantic_core="9.3.0", pydantic_settings="9.4.0"
)
PINNED_TEXT = "anthropic 9.1.0, pydantic 9.2.0, pydantic-core 9.3.0, pydantic-settings 9.4.0"


def test_installed_dependencies_are_the_versions_the_process_imports() -> None:
    assert installed_dependencies() == DependencyVersions(
        anthropic=anthropic.__version__,
        pydantic=pydantic.VERSION,
        pydantic_core=pydantic_core.__version__,
        pydantic_settings=pydantic_settings.__version__,
    )


def test_the_plan_shows_the_installed_versions_before_any_call(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_main(tmp_path, "--prompt", "v2", dependencies=lambda: PINNED) == 2
    assert f"installed: {PINNED_TEXT}\n" in capsys.readouterr().out
    assert not (tmp_path / "runs").exists()


def test_a_run_records_the_installed_versions_in_its_config_and_report(tmp_path: Path) -> None:
    code = run_main(
        tmp_path, "--prompt", "v2", "--split", "holdout", "--confirm",
        factory=ClientFactory(), dependencies=lambda: PINNED,
    )  # fmt: skip
    assert code == 0
    out = run_dir(tmp_path)
    raw = json.loads((out / CONFIG_FILENAME).read_text(encoding="utf-8"))
    assert raw["config"]["dependencies"] == {
        "anthropic": "9.1.0",
        "pydantic": "9.2.0",
        "pydantic_core": "9.3.0",
        "pydantic_settings": "9.4.0",
    }
    report = (out / REPORT_FILENAME).read_text(encoding="utf-8")
    header = report.split("## ", 2)[1]
    assert header.endswith(
        "| anthropic version | 9.1.0 |\n"
        "| pydantic version | 9.2.0 |\n"
        "| pydantic-core version | 9.3.0 |\n"
        "| pydantic-settings version | 9.4.0 |\n\n"
    )
    assert report_for_directory(out) == report


def test_without_an_override_a_run_records_what_is_installed(tmp_path: Path) -> None:
    run_main(tmp_path, "--prompt", "v2", "--split", "holdout", "--confirm", factory=ClientFactory())
    summary = RunSummary.model_validate_json((run_dir(tmp_path) / CONFIG_FILENAME).read_bytes())
    assert summary.config.dependencies == installed_dependencies()


@pytest.mark.parametrize(
    "update",
    [{"anthropic": ""}, {"pydantic": "2.14.4 "}, {"pydantic_core": None}, {"uvicorn": "1.0"}],
)
def test_dependency_versions_must_be_four_non_empty_tokens(update: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        DependencyVersions.model_validate({**PINNED.model_dump(), **update})


@pytest.mark.parametrize("name", [*EXPERIMENT_1_RUNS, EXPERIMENT_2_RUN])
def test_committed_runs_keep_their_config_without_dependency_versions(name: str) -> None:
    # Their config.json is evidence: it is read as recorded, never rewritten with the field.
    config = runner.DEFAULT_OUTPUT_DIR / name / CONFIG_FILENAME
    assert "dependencies" not in json.loads(config.read_text(encoding="utf-8"))["config"]
    assert RunSummary.model_validate_json(config.read_bytes()).config.dependencies is None


def test_the_holdout_split_has_60_variants(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run_main(tmp_path, "--prompt", "v1", "--split", "holdout")
    assert "60 variants x 1 runs = 60 calls" in capsys.readouterr().out


@pytest.mark.parametrize(
    "args",
    [
        ["--runs", "0"],
        ["--max-cost-micro-usd", "-1"],
        ["--split", "edge-low"],
        ["--effort", "max"],
    ],
)
def test_bad_arguments_are_rejected(tmp_path: Path, args: list[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        run_main(tmp_path, "--prompt", "v2", *args)
    assert exc.value.code == 2


def test_an_unknown_prompt_version_fails_before_any_client_is_built(tmp_path: Path) -> None:
    with pytest.raises(PromptIntegrityError, match="'v9' not in manifest"):
        run_main(tmp_path, "--prompt", "v9", "--confirm")


def test_it_refuses_to_run_when_labels_have_problems(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(runner, "load_seeds", lambda: SEED_LIST[:-1])
    assert run_main(tmp_path, "--prompt", "v2", "--confirm") == 1
    assert "expected 15 seeds, found 14" in capsys.readouterr().out


def test_it_refuses_to_run_when_a_variant_breaks_its_invariant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(runner, "invariant_problems", lambda v: ["broken"])
    assert run_main(tmp_path, "--prompt", "v2", "--confirm") == 1
    assert "variants break their invariants" in capsys.readouterr().out


# --- A confirmed run ----------------------------------------------------------------------


def test_a_confirmed_run_assesses_every_variant_and_writes_its_outputs(tmp_path: Path) -> None:
    factory = ClientFactory()
    code = run_main(
        tmp_path, "--prompt", "v2", "--split", "holdout", "--runs", "2", "--confirm",
        factory=factory,
    )  # fmt: skip
    assert code == 0
    assert len(factory.settings) == 1  # one client for the whole run
    assert len(factory.client.requests) == 120

    out = run_dir(tmp_path)
    assert out.name == RUN_DIR_NAME
    assert sorted(p.name for p in out.iterdir()) == [
        CONFIG_FILENAME,
        REPORT_FILENAME,
        "run-1.jsonl",
        "run-2.jsonl",
    ]
    holdout = {v.variant_id for v in DATASET if v.split is Split.HOLDOUT}
    for n in (1, 2):
        records = list(read_records([out / f"run-{n}.jsonl"]))
        assert {r.variant_id for r in records} == holdout
        assert {r.run for r in records} == {n}
        assert all(r.assessment.prompt_version == "v2" for r in records)

    summary = RunSummary.model_validate_json((out / CONFIG_FILENAME).read_bytes())
    assert summary.config.planned_calls == summary.outcome.completed_calls == 120
    assert summary.outcome.total_cost_micro_usd == 120 * COST_PER_CALL
    assert summary.outcome.stopped_early is None
    assert summary.config.hypotheses == HYPOTHESES
    assert (
        summary.config.prompt_sha256 == load_classifier_prompt(Settings().prompts_dir, "v2").sha256
    )
    assert (out / REPORT_FILENAME).read_text(encoding="utf-8") == report_for_directory(out)


def test_variants_where_no_rule_fires_are_assessed_with_no_findings_or_alerts(
    tmp_path: Path,
) -> None:
    factory = ClientFactory()
    run_main(tmp_path, "--prompt", "v2", "--split", "holdout", "--confirm", factory=factory)
    records = list(read_records([run_dir(tmp_path) / "run-1.jsonl"]))
    quiet = [r for r in records if not SEEDS[r.seed_id].expected_rules]
    assert {r.seed_id for r in quiet} == {"S01-T", "S02-T", "S03-T", "S04-T", "S05-T", "S07",
                                          "S08", "S09", "S10"}  # fmt: skip
    assert all(r.assessment.alert_ids == () for r in quiet)
    by_tx = {req.user_content: req for req in factory.client.requests}
    for v in DATASET:
        if v.split is Split.HOLDOUT and not SEEDS[v.seed_id].expected_rules:
            i = call_inputs(v)
            assert i.findings == [] and i.alert_ids == []
            assert any(v.transaction.transaction_id in content for content in by_tx)


def test_the_runner_honours_atm_settings_unless_a_flag_overrides_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ATM_MAX_TOKENS", "1000")
    factory = ClientFactory()
    run_main(tmp_path, "--prompt", "v2", "--split", "holdout", "--confirm", factory=factory)
    assert factory.settings[0].max_tokens == 1000
    flagged = ClientFactory()
    run_main(
        tmp_path / "flag", "--prompt", "v2", "--split", "holdout", "--max-tokens", "500",
        "--confirm", factory=flagged,
    )  # fmt: skip
    assert flagged.settings[0].max_tokens == 500


# --- Cost cap -----------------------------------------------------------------------------


def worst_case_per_call(prompt_version: str, split: Split) -> int:
    settings = Settings.model_validate({"prompt_version": prompt_version})
    prompt = load_classifier_prompt(settings.prompts_dir, prompt_version)
    inputs = [call_inputs(v) for v in DATASET if v.split is split]
    return estimate(inputs, 1, settings, prompt.text).worst_case_per_call_micro_usd


def test_the_cost_cap_stops_cleanly_and_keeps_the_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Room for exactly three calls: each needs its worst case free, and costs 200.
    cap = worst_case_per_call("v2", Split.HOLDOUT) + 2 * COST_PER_CALL
    factory = ClientFactory()
    code = run_main(
        tmp_path, "--prompt", "v2", "--split", "holdout", "--runs", "2",
        "--max-cost-micro-usd", str(cap), "--confirm", factory=factory,
    )  # fmt: skip
    assert code == 0
    assert len(factory.client.requests) == 3
    out = run_dir(tmp_path)
    assert len(list(read_records([out / "run-1.jsonl"]))) == 3
    assert not (out / "run-2.jsonl").exists()
    summary = RunSummary.model_validate_json((out / CONFIG_FILENAME).read_bytes())
    assert summary.outcome.completed_calls == 3
    assert summary.outcome.total_cost_micro_usd == 3 * COST_PER_CALL <= cap
    assert summary.outcome.stopped_early is not None
    assert summary.outcome.stopped_early.startswith("cost cap")
    assert "stopped early: cost cap" in capsys.readouterr().out
    assert "| stopped early | cost cap" in (out / REPORT_FILENAME).read_text(encoding="utf-8")


def test_a_zero_cap_makes_no_calls(tmp_path: Path) -> None:
    factory = ClientFactory()
    run_main(
        tmp_path, "--prompt", "v2", "--split", "holdout", "--max-cost-micro-usd", "0",
        "--confirm", factory=factory,
    )  # fmt: skip
    assert factory.client.requests == []
    summary = RunSummary.model_validate_json((run_dir(tmp_path) / CONFIG_FILENAME).read_bytes())
    assert summary.outcome.completed_calls == 0


def test_the_default_cap_is_the_printed_worst_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run_main(tmp_path, "--prompt", "v2", "--split", "holdout")
    out = capsys.readouterr().out
    worst = out.split(" worst case")[0].rsplit(", ", 1)[1].split(" ")[0]
    assert f"cost cap: {worst} micro-USD" in out


def test_the_estimate_scales_with_runs_and_bounds_the_expected_cost() -> None:
    settings = Settings.model_validate({"prompt_version": "v2"})
    prompt = load_classifier_prompt(settings.prompts_dir, "v2")
    inputs = [call_inputs(v) for v in DATASET if v.split is Split.DEV]
    one, three = (
        estimate(inputs, 1, settings, prompt.text),
        estimate(inputs, 3, settings, prompt.text),
    )
    assert (one.calls, three.calls) == (120, 360)
    assert three.expected_micro_usd == 3 * one.expected_micro_usd
    assert 0 < one.expected_micro_usd < one.worst_case_micro_usd
    assert one.worst_case_per_call_micro_usd * 120 >= one.worst_case_micro_usd


# --- The runner hands the assessor what production would ---------------------------------


class RecordingAssessor:
    def __init__(self) -> None:
        self.calls: list[tuple[list[tuple[str, str]], list[str], AssessmentContext]] = []

    def assess(
        self,
        tx: Transaction,
        findings: Sequence[tuple[str, str]],
        alert_ids: Sequence[str],
        context: AssessmentContext,
    ) -> ModelAssessment:
        self.calls.append((list(findings), list(alert_ids), context))
        raise _Stop


class _Stop(Exception):
    pass


@pytest.mark.parametrize("variant", [v for v in DATASET if v.split is Split.DEV][::4],
                         ids=lambda v: v.variant_id)  # fmt: skip
def test_call_inputs_match_the_production_pipeline(variant: Any) -> None:
    tx = variant.transaction
    assessor = RecordingAssessor()
    with contextlib.suppress(_Stop):
        monitor_transaction(
            tx, variant.mandate_map, variant.history, now=tx.initiated_at, assessor=assessor
        )
    i = call_inputs(variant)
    if SEEDS[variant.seed_id].expected_rules:
        assert assessor.calls == [(i.findings, i.alert_ids, i.context)]
    else:
        # Production gating is unchanged: no alert, no model call. Only the runner asks.
        assert assessor.calls == []
        assert i.findings == [] and i.alert_ids == []


def test_run_outputs_are_ignored_by_git() -> None:
    ignored = (Path(__file__).resolve().parents[1] / ".gitignore").read_text(encoding="utf-8")
    assert "evals/runs/" in ignored.splitlines()
    assert runner.DEFAULT_OUTPUT_DIR.parts[-2:] == ("evals", "runs")


def test_a_crashed_run_still_leaves_its_configuration(tmp_path: Path) -> None:
    class Boom(Exception):
        pass

    class CrashingClient(FakeMessagesClient):
        def create(self, request: ClassifierRequest) -> Message:
            if len(self.requests) == 2:
                raise Boom
            return super().create(request)

    client = CrashingClient(valid_message())
    with pytest.raises(Boom):
        run_main(
            tmp_path, "--prompt", "v2", "--split", "holdout", "--confirm",
            factory=lambda _settings: client,
        )  # fmt: skip
    out = run_dir(tmp_path)
    summary = RunSummary.model_validate_json((out / CONFIG_FILENAME).read_bytes())
    assert summary.outcome == runner.UNFINISHED
    assert len(list(read_records([out / "run-1.jsonl"]))) == 2
    assert "did not finish" in report_for_directory(out)
