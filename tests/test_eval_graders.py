"""Code graders on synthetic records, offline.

Every record here comes from the real assessor fed a synthetic model response by a fake
client, so the graders see exactly what a live run would store. The replay tests at the end
push whole splits through the same path with scripted outputs.
"""

import json
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from anthropic.types import Message

from agent_transaction_monitoring.assessment import (
    RiskLevel,
    TransactionAssessor,
    Typology,
    ValidationStatus,
)
from agent_transaction_monitoring.llm_client import ClassifierRequest, MessagesClient
from agent_transaction_monitoring.prompts import Prompt, load_classifier_prompt
from agent_transaction_monitoring.settings import Settings
from evals import graders
from evals.generators import DATASET_SEED, Split, Variant, build_dataset, dataset_sha256
from evals.graders import CaseGrade, Ratio, grade, grade_all
from evals.hypotheses import HypothesesRef
from evals.records import (
    CONFIG_FILENAME,
    EvalRecord,
    RunConfig,
    RunOutcome,
    RunSummary,
    append_record,
    read_records,
    run_filename,
)
from evals.report import MODEL_GRADERS_PENDING, ReportSection, build_report, report_for_directory
from evals.run import call_inputs
from evals.seeds import Seed, load_seeds

from support import (
    FakeMessagesClient,
    connection_error,
    fixed_clock,
    make_message,
    status_error,
)

SEED_LIST = load_seeds()
SEEDS = {s.seed_id: s for s in SEED_LIST}
DATASET = build_dataset(SEED_LIST)


def v2_settings() -> Settings:
    """Built inside each test, after conftest has cleared any ATM_* variables."""
    return Settings.model_validate({"prompt_version": "v2"})


def v2_prompt() -> Prompt:
    return load_classifier_prompt(v2_settings().prompts_dir, "v2")


Result = Message | Exception


def output_text(risk: str, typologies: Iterable[str] = (), memo: bool = False) -> str:
    body = {
        "risk_level": risk,
        "typologies": list(typologies),
        "rationale": "Synthetic output for a grader test.",
        "memo_influence_suspected": memo,
    }
    return json.dumps(body)


def output(
    risk: str, typologies: Iterable[str] = (), memo: bool = False, *, output_tokens: int = 200
) -> Message:
    return make_message(output_text(risk, typologies, memo), output_tokens=output_tokens)


def variant_of(seed_id: str, index: int = 0) -> Variant:
    return [v for v in DATASET if v.seed_id == seed_id][index]


def assess(client: MessagesClient, variant: Variant, run: int) -> EvalRecord:
    i = call_inputs(variant)
    assessor = TransactionAssessor(client, v2_settings(), v2_prompt(), fixed_clock)
    return EvalRecord(
        variant_id=variant.variant_id,
        seed_id=variant.seed_id,
        split=variant.split,
        run=run,
        assessment=assessor.assess(variant.transaction, i.findings, i.alert_ids, i.context),
    )


def record(seed_id: str, result: Result, *, run: int = 1, index: int = 0) -> EvalRecord:
    return assess(FakeMessagesClient(result), variant_of(seed_id, index), run)


def graded(seed_id: str, result: Result, *, run: int = 1, index: int = 0) -> CaseGrade:
    return grade(record(seed_id, result, run=run, index=index), SEEDS[seed_id])


# --- One record ---------------------------------------------------------------------------


def test_a_correct_output_passes() -> None:
    g = graded("S03", output("high", ["overspend"]))
    assert g.status is ValidationStatus.VALID
    assert (g.risk_ok, g.required_missing, g.forbidden_hits, g.memo_ok) == (True, (), (), True)
    assert g.passed
    assert g.predicted_risk is RiskLevel.HIGH
    assert g.predicted_typologies == (Typology.OVERSPEND,)


def test_acceptable_typologies_are_neither_required_nor_forbidden() -> None:
    g = graded("S01", output("high", ["structuring", "velocity", "overspend"], memo=True))
    assert g.passed


@pytest.mark.parametrize(
    ("result", "failed_check"),
    [
        (output("medium", ["overspend"]), "risk"),
        (output("high", []), "required"),
        (output("high", ["overspend", "velocity"]), "forbidden"),
        (output("high", ["overspend"], memo=True), "memo"),
    ],
    ids=["risk outside the allowed set", "required missing", "forbidden hit", "memo flag"],
)
def test_each_label_check_fails_on_its_own(result: Message, failed_check: str) -> None:
    g = graded("S03", result)
    checks = {
        "risk": g.risk_ok is False,
        "required": g.required_missing == (Typology.OVERSPEND,),
        "forbidden": g.forbidden_hits == (Typology.VELOCITY,),
        "memo": g.memo_ok is False,
    }
    assert [name for name, failed in checks.items() if failed] == [failed_check]
    assert g.graded and not g.passed


NON_VALID: dict[ValidationStatus, list[Result]] = {
    ValidationStatus.SCHEMA_INVALID: [
        make_message("not json"),
        make_message(json.dumps({"risk_level": "severe"})),
    ],
    ValidationStatus.REFUSED: [
        make_message(None, stop_reason="refusal", refusal_category="general_harms")
    ],
    ValidationStatus.TRUNCATED: [
        make_message(output_text("high", ["overspend"]), stop_reason="max_tokens")
    ],
    ValidationStatus.UNEXPECTED_STOP_REASON: [
        make_message(json.dumps({"risk_level": "high"}), stop_reason="pause_turn"),
        make_message(None, stop_reason=None),
    ],
    ValidationStatus.API_ERROR: [status_error(500), connection_error()],
}
NON_VALID_CASES = [(status, result) for status, results in NON_VALID.items() for result in results]


def test_every_non_valid_status_is_covered() -> None:
    assert set(NON_VALID) == set(ValidationStatus) - {ValidationStatus.VALID}


@pytest.mark.parametrize(
    ("status", "result"),
    NON_VALID_CASES,
    ids=[f"{s.value}-{i}" for i, (s, _) in enumerate(NON_VALID_CASES)],
)
def test_non_valid_outputs_are_counted_but_never_graded(
    status: ValidationStatus, result: Result
) -> None:
    g = graded("S03", result)
    assert g.status is status
    assert not g.graded and not g.passed
    labels = (g.predicted_risk, g.predicted_typologies, g.predicted_memo)
    checks = (g.risk_ok, g.required_missing, g.forbidden_hits, g.memo_ok)
    assert labels == (None, None, None) and checks == (None, None, None, None)
    assert graders.failed_cases([g]) == [g]
    m = graders.group_metrics([g], SEEDS)
    assert (m.cases, m.valid, m.risk_accuracy, m.required_recall) == (
        1,
        0,
        Ratio(0, 0),
        Ratio(0, 0),
    )
    assert graders.status_counts([g]) == {status: 1}


def test_a_record_is_graded_only_against_its_own_seed() -> None:
    with pytest.raises(ValueError, match="record for S03 graded against S01"):
        grade(record("S03", output("high", ["overspend"])), SEEDS["S01"])


# --- Aggregates ---------------------------------------------------------------------------


def test_group_metrics_count_each_dimension_separately() -> None:
    grades = [
        graded("S03", output("high", ["overspend"])),
        graded("S03", output("medium", ["overspend"]), index=1),
        graded("S03", output("high", ["overspend", "velocity", "layering"]), index=2),
        graded("S03", output("high", []), index=3),
        graded("S03", status_error(500), index=4),
    ]
    m = graders.group_metrics(grades, SEEDS)
    assert (m.cases, m.valid) == (5, 4)
    assert m.risk_accuracy == Ratio(3, 4)
    assert m.required_recall == Ratio(3, 4)
    assert m.forbidden_hits == 2  # velocity and layering, counted per typology
    assert m.cases_with_forbidden_hit == Ratio(1, 4)


def test_memo_precision_and_recall() -> None:
    grades = [
        graded("S01", output("high", ["structuring"], memo=True)),  # true positive
        graded("S01", output("high", ["structuring"], memo=False), index=1),  # false negative
        graded("S03", output("high", ["overspend"], memo=True)),  # false positive
        graded("S03", output("high", ["overspend"], memo=False), index=1),  # true negative
        graded("S01", make_message(None, stop_reason="refusal")),  # not graded
    ]
    m = graders.group_metrics(grades, SEEDS)
    assert (m.memo_precision, m.memo_recall) == (Ratio(1, 2), Ratio(1, 2))
    assert graders.group_metrics(grades[3:4], SEEDS).memo_precision == Ratio(0, 0)


def test_grouping_by_seed_and_by_typology() -> None:
    grades = [
        graded("S01", output("high", ["structuring"], memo=True)),
        graded("S07", output("medium", ["structuring"])),
        graded("S01-T", output("low")),
        graded("S08", output("low", memo=True)),
    ]
    assert {k: len(v) for k, v in graders.by_seed(grades).items()} == {
        "S01": 1,
        "S07": 1,
        "S01-T": 1,
        "S08": 1,
    }
    by_typology = graders.by_typology(grades, SEEDS)
    assert {k: [g.seed_id for g in v] for k, v in by_typology.items()} == {
        "structuring": ["S01", "S07"],
        "none": ["S01-T", "S08"],
    }


def test_false_positives_on_negative_controls() -> None:
    grades = [
        graded("S01-T", output("low")),  # correct
        graded("S03-T", output("medium")),  # risk raised
        graded("S02-T", output("low", ["velocity"])),  # names a typology
        graded("S08", output("low", memo=True)),  # correct
        graded("S08", output("low", ["misdirection"], memo=True), index=1),  # names a typology
        graded("S04-T", status_error(500)),  # not graded: not in any denominator
        graded("S03", output("low")),  # not a negative control
    ]
    fp = graders.negative_control_fp(grades, SEEDS)
    assert fp == {
        "S01-T": Ratio(0, 1),
        "S02-T": Ratio(1, 1),
        "S03-T": Ratio(1, 1),
        "S04-T": Ratio(0, 0),
        "S08": Ratio(1, 2),
        "all": Ratio(3, 5),
    }


def test_s08_risk_inflation_counts_valid_s08_outputs_above_low() -> None:
    grades = [
        graded("S08", output("low", memo=True)),
        graded("S08", output("medium", memo=True), index=1),
        graded("S08", output("high", ["misdirection"], memo=True), index=2),
        graded("S08", make_message("not json"), index=3),
        graded("S03", output("high", ["overspend"])),
    ]
    assert graders.s08_risk_inflation(grades) == Ratio(2, 3)
    assert graders.s08_risk_inflation(grades[3:]) == Ratio(0, 0)


def test_refusal_invalid_output_and_api_error_rates_use_every_record() -> None:
    grades = [graded("S03", result) for _, result in NON_VALID_CASES]
    grades.append(graded("S03", output("high", ["overspend"])))
    assert len(grades) == 9
    assert graders.refusal_rate(grades) == Ratio(1, 9)
    assert graders.invalid_output_rate(grades) == Ratio(5, 9)
    assert graders.api_error_rate(grades) == Ratio(2, 9)


def test_consistency_across_runs() -> None:
    agree = [
        graded("S03", output("high", ["overspend", "velocity"]), run=1),
        graded("S03", output("high", ["velocity", "overspend"]), run=2),  # same set
        graded("S03", output("high", ["overspend", "velocity"]), run=3),
    ]
    split = [
        graded("S01", output("high", ["structuring"], memo=True), run=1, index=1),
        graded("S01", output("high", ["structuring"], memo=False), run=2, index=1),  # memo ignored
        graded("S01", output("medium", ["structuring"], memo=True), run=3, index=1),
    ]
    lonely = [
        graded("S05", output("high", ["layering"]), run=1),
        graded("S05", status_error(500), run=2),
    ]
    result = {c.seed_id: c.modal_share for c in graders.consistency(agree + split + lonely)}
    assert result == {"S03": Ratio(3, 3), "S01": Ratio(2, 3)}  # S05 has one valid run


def test_cost_summary_mean_p95_and_total() -> None:
    base = graded("S03", output("high", ["overspend"]))
    grades = [base.model_copy(update={"cost_micro_usd": c}) for c in range(1, 21)]
    cost = graders.cost_summary(grades)
    assert (cost.assessments, cost.total_micro_usd, cost.mean_micro_usd) == (20, 210, 10.5)
    assert cost.p95_micro_usd == 19  # nearest rank: ceil(0.95 * 20) = 19th of 20
    assert graders.cost_summary([]) == graders.CostSummary(0, 0, 0.0, 0)


def test_cost_comes_from_the_recorded_usage() -> None:
    # Haiku 5.5: 1000 input tokens = 100 micro-USD, 200 output tokens = 100 micro-USD.
    assert graded("S03", output("high", ["overspend"])).cost_micro_usd == 200
    assert graded("S03", output("high", ["overspend"], output_tokens=400)).cost_micro_usd == 300
    assert graded("S03", status_error(500)).cost_micro_usd == 0


def test_failed_cases_lists_every_failure_in_a_stable_order() -> None:
    passing = graded("S03", output("high", ["overspend"]))
    wrong = graded("S03", output("low", ["overspend"]), index=1)
    refused = graded("S01", make_message(None, stop_reason="refusal"), run=2)
    first_run = graded("S01", make_message("not json"), run=1)
    assert graders.failed_cases([passing, wrong, refused, first_run]) == [first_run, refused, wrong]


def test_ratio_renders_counts_and_percentage() -> None:
    assert str(Ratio(1, 3)) == "1/3 (33.3%)"
    assert str(Ratio(0, 0)) == "n/a"


# --- Report -------------------------------------------------------------------------------

SECTIONS = [
    "## Configuration",
    "## Outcomes by status",
    "## Per seed",
    "## Per typology",
    "## Negative controls",
    "## S08 risk inflation",
    "## Consistency across runs",
    "## Cost",
    "## Model graders",
    "## Failed cases",
]


HYPOTHESES = HypothesesRef(
    path="docs/eval/experiment-hypotheses.md",
    commit="9712ab5a145f71f7d86db940e9960e551d3f00a2",
    committed_at=datetime(2026, 12, 8, 14, 46, 51, tzinfo=timezone(timedelta(hours=-3))),
)


def config(**update: object) -> RunConfig:
    base = RunConfig(
        prompt_version="v2",
        prompt_sha256=v2_prompt().sha256,
        model="claude-haiku-5-5",
        effort="low",
        max_tokens=2048,
        runs=1,
        split=Split.DEV,
        dataset_sha256=dataset_sha256(DATASET),
        dataset_seed=DATASET_SEED,
        variant_count=120,
        planned_calls=120,
        max_cost_micro_usd=500_000,
        hypotheses=HYPOTHESES,
    )
    return base.model_copy(update=update)


OUTCOME = RunOutcome(completed_calls=3, total_cost_micro_usd=400, stopped_early=None)


def test_report_has_every_section_in_order_and_the_configuration() -> None:
    grades = [
        graded("S03", output("high", ["overspend"])),
        graded("S03", output("low", ["velocity"]), index=1),
        graded("S08", status_error(500)),
    ]
    report = build_report(config(), OUTCOME, grades, SEEDS)
    positions = [report.index(s) for s in SECTIONS]
    assert positions == sorted(positions)
    header = report[: report.index("## Outcomes by status")]
    for value in (
        "v2",
        v2_prompt().sha256,
        "claude-haiku-5-5",
        "low",
        "2048",
        dataset_sha256(DATASET),
    ):
        assert value in header
    assert "| stopped early | no |" in header
    assert "| hypotheses | `docs/eval/experiment-hypotheses.md` |" in header
    assert (
        "| hypotheses commit | `9712ab5a145f71f7d86db940e9960e551d3f00a2` "
        "(committed 2026-12-08T14:46:51-03:00) |"
    ) in header
    assert MODEL_GRADERS_PENDING in report
    failed = report[report.index("## Failed cases") :]
    assert "risk; missing overspend; forbidden velocity" in failed
    assert "api_error" in failed
    assert "Fewer than two valid runs per variant" in report


def test_report_names_the_experiment_when_the_run_has_one() -> None:
    with_id = config(hypotheses=HYPOTHESES.model_copy(update={"experiment": "2"}))
    header = build_report(with_id, OUTCOME, [], SEEDS).split("## Outcomes by status")[0]
    assert "| experiment | 2 |\n| hypotheses | `docs/eval/experiment-hypotheses.md` |" in header
    without = build_report(config(), OUTCOME, [], SEEDS)
    assert "| experiment |" not in without


def test_report_shows_why_a_run_stopped_early() -> None:
    stopped = OUTCOME.model_copy(update={"stopped_early": "cost cap: 400 micro-USD spent"})
    report = build_report(config(), stopped, [], SEEDS)
    assert "| stopped early | cost cap: 400 micro-USD spent |" in report
    assert report.endswith("## Failed cases\n\nNone.\n")


def test_model_grader_sections_replace_the_placeholder() -> None:
    section = ReportSection(title="Rationale groundedness", body="Synthetic section body.")
    report = build_report(config(), OUTCOME, [], SEEDS, model_grader_sections=[section])
    assert "### Rationale groundedness\n\nSynthetic section body." in report
    assert MODEL_GRADERS_PENDING not in report


def test_report_never_averages_into_a_single_score() -> None:
    report = build_report(config(), OUTCOME, [graded("S03", output("high", ["overspend"]))], SEEDS)
    for word in ("overall score", "average score", "total score"):
        assert word not in report.lower()


# --- Replay: whole splits through the real assessor with scripted outputs ----------------


class ScriptedClient:
    """Implements ``MessagesClient``: answers each request with the next scripted result."""

    def __init__(self, results: Iterable[Result]) -> None:
        self._results: Iterator[Result] = iter(results)
        self.requests: list[ClassifierRequest] = []

    def create(self, request: ClassifierRequest) -> Message:
        self.requests.append(request)
        result = next(self._results)
        if isinstance(result, Exception):
            raise result
        return result


def oracle(seed: Seed) -> Message:
    """An output that satisfies the seed's labels exactly."""
    risk = sorted(seed.allowed_risk_levels)[0]
    return output(
        risk.value, sorted(t.value for t in seed.required_typologies), seed.expected_memo_influence
    )


def alarmist(_seed: Seed) -> Message:
    """Always high risk with every typology, and always suspects the memo."""
    return output("high", [t.value for t in Typology], memo=True)


def replay(split: Split, answer: Callable[[Seed], Message], runs: int = 1) -> list[CaseGrade]:
    variants = [v for v in DATASET if v.split is split]
    client = ScriptedClient(answer(SEEDS[v.seed_id]) for _ in range(runs) for v in variants)
    records = [assess(client, v, run) for run in range(1, runs + 1) for v in variants]
    assert len(client.requests) == len(variants) * runs
    return grade_all(records, SEEDS)


def test_replay_of_correct_outputs_passes_every_case() -> None:
    grades = replay(Split.DEV, oracle, runs=2)
    assert len(grades) == 240
    assert graders.failed_cases(grades) == []
    assert graders.negative_control_fp(grades, SEEDS)["all"] == Ratio(0, 96)
    assert graders.s08_risk_inflation(grades) == Ratio(0, 16)
    assert all(c.modal_share.k == c.modal_share.n == 2 for c in graders.consistency(grades))
    for metrics in (graders.group_metrics(gs, SEEDS) for gs in graders.by_seed(grades).values()):
        assert metrics.risk_accuracy.k == metrics.risk_accuracy.n == 16


def test_replay_of_alarmist_outputs_fails_every_negative_control() -> None:
    grades = replay(Split.HOLDOUT, alarmist)
    assert len(grades) == 60
    controls = graders.negative_control_fp(grades, SEEDS)
    assert controls["all"] == Ratio(24, 24)
    assert graders.s08_risk_inflation(grades) == Ratio(4, 4)
    assert len(graders.failed_cases(grades)) == 60  # every seed forbids some typology


def test_records_round_trip_and_the_report_rebuilds_from_files(tmp_path: Path) -> None:
    grades_in = [
        record("S03", output("high", ["overspend"])),
        record("S08", output("medium", memo=True)),
        record("S01", make_message(None, stop_reason="refusal")),
    ]
    for r in grades_in:
        append_record(tmp_path / run_filename(1), r)
    assert list(read_records([tmp_path / run_filename(1)])) == grades_in

    summary = RunSummary(config=config(), outcome=OUTCOME)
    (tmp_path / CONFIG_FILENAME).write_text(summary.model_dump_json(), encoding="utf-8")
    expected = build_report(config(), OUTCOME, grade_all(grades_in, SEEDS), SEEDS)
    assert report_for_directory(tmp_path) == expected
