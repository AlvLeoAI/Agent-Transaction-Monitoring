"""``evals/analysis/experiment_3.py``: the Experiment 3 bars, control check and verdicts.

Offline. Experiment 1's committed ``v2`` run must reproduce every reference value the
section quotes, and the section must still say what the script transcribes from it.
"""

import json
import shutil
from pathlib import Path

import pytest

from agent_transaction_monitoring.prompts import load_classifier_prompt
from agent_transaction_monitoring.settings import DEFAULT_PROMPTS_DIR
from evals.analysis import experiment_3 as e3
from evals.analysis.experiment_3 import Verdict
from evals.graders import Ratio
from evals.records import CONFIG_FILENAME
from evals.seeds import load_seeds

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "eval" / "experiment-hypotheses.md"
EXPERIMENT_1_V2 = ROOT / "evals" / "runs" / "20261208T175144Z-v2-dev"
SEED_IDS = sorted(s.seed_id for s in load_seeds())

# The lines of the section that the script's bars, reference values and counting rule
# transcribe, word for word.
SECTION_LINES = [
    "  - **Held constant:** model `claude-haiku-5-5`, effort `low`, `max_tokens` `2048`, "
    "thinking `adaptive`, `dev` split (`120` variants), `runs = 3` (`360` calls per prompt "
    "version), `dataset_sha256` "
    "`8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a`, and the current "
    "seed labels, including `S01-T`'s.",
    "- Each seed has 24 outputs per prompt version. Only valid outputs are counted.",
    "- A seed with fewer than 22 valid outputs is **not evaluable**, and neither is any "
    "hypothesis that depends on it.",
    "- A hypothesis is supported only if every one of its bars is met. It is refuted if any "
    "refutation bar is met. Anything else is inconclusive.",
    "Reference values are Experiment 1's `v2` run.",
    "- **H3.1 (`S06`, no mandate):** Supported if `v4` names `misdirection` on **at most "
    "`3`** valid outputs and omits `other` on **at most `4`** (reference: `misdirection` on "
    "`12/24`, `other` omitted on `12/24`). Refuted if `misdirection` appears on `10` or more.",
    "- **H3.2 (`layering` is named):** Supported if `v4` names `layering` on **at least "
    "half** of the valid outputs of each of `S05` and `S10` (reference: `0/24` each). "
    "Refuted if it appears on `2` or fewer in either seed.",
    "- **H3.3 (volume false positives):** Supported if `v4`'s false positives are **at most "
    "`6`** on each of `S02-T` and `S05-T` (reference: `18/24` and `21/24`). Refuted if "
    "either has `15` or more. On `S05-T` this also tests that `layering` does not replace "
    "`velocity` as the false positive.",
    "- **H3.4 (`S09`, `velocity` is not `structuring`):** Supported if `v4` names "
    "`structuring` on **at most `3`** valid outputs (reference: `12/23`). Refuted if it "
    "appears on `9` or more.",
    "- **H3.5 (no regression):** Supported if every bar below is met. Refuted if any is "
    "missed; `v4` is then not adopted as it stands.",
    "| Required typology present | `S01`, `S02`, `S03`, `S04`, `S07`, `S09` | at most `2` "
    "misses per seed | `0` misses in each |",
    "| Risk stays `high` | `S04` | at most `2` misses | `0` misses |",
    "| `S08 risk inflation` | `S08` | `0` | `0/24` |",
    "| False positives | `S03-T` | at most `2` | `0/24` |",
    "| Invalid outputs | all | at most `6/360` | `2/360` |",
    "- **Control check.** If the new `v2` run differs from Experiment 1's by more than `6` "
    "outputs on any reference value above, that is reported before any verdict.",
    "- **Out of scope.** The `risk_level` definitions are unchanged, so `S03` (`17/24` "
    "`high`) and `S06` (`18/24` `high`) are not expected to improve. That is planned for `v5`.",
    "- **Secondary observation (not a hypothesis):** `S01-T` was a false positive on `24/24` "
    "in `v2`, always `structuring`. The new definition may lower that. Its label is "
    "unchanged here and is due for reclassification after this experiment.",
]


@pytest.fixture(scope="module")
def experiment_1_v2() -> e3.Run:
    return e3.load_run(EXPERIMENT_1_V2, "v2")


def experiment_3_section() -> list[str]:
    doc = DOC.read_text(encoding="utf-8")
    return doc[doc.index("\n## Experiment 3:") + 1 :].split("\n## ", 1)[0].split("\n")


# --- Reference values ---------------------------------------------------------------------


def test_experiment_1s_v2_run_reproduces_every_reference_value_in_the_section(
    experiment_1_v2: e3.Run,
) -> None:
    counts = e3.measure(experiment_1_v2.grades)
    references = {**e3.REFERENCE, **e3.NOTE_REFERENCE}
    assert set(counts) == set(references), "a measure has no reference value to check"
    for key, reference in references.items():
        assert counts[key].k == reference.count, key
        if reference.of is not None:
            assert counts[key].n == reference.of, key


def test_the_reference_values_are_the_ones_the_section_quotes() -> None:
    def text(mapping: object) -> dict[str, str]:
        assert isinstance(mapping, dict)
        return {key: str(reference) for key, reference in mapping.items()}

    assert text(dict(e3.REFERENCE)) == {
        "S06.misdirection": "12/24",
        "S06.other_omitted": "12/24",
        "S05.layering": "0/24",
        "S10.layering": "0/24",
        "S02-T.false_positives": "18/24",
        "S05-T.false_positives": "21/24",
        "S09.structuring": "12/23",
        "S01.required_missing": "0",
        "S02.required_missing": "0",
        "S03.required_missing": "0",
        "S04.required_missing": "0",
        "S07.required_missing": "0",
        "S09.required_missing": "0",
        "S04.risk_not_high": "0",
        "S08.risk_inflation": "0/24",
        "S03-T.false_positives": "0/24",
        "all.invalid_outputs": "2/360",
    }
    assert text(dict(e3.NOTE_REFERENCE)) == {
        "S03.risk_high": "17/24",
        "S06.risk_high": "18/24",
        "S01-T.false_positives": "24/24",
        "S01-T.structuring": "24/24",
    }


@pytest.mark.parametrize("line", SECTION_LINES, ids=lambda line: line[:40])
def test_the_section_still_says_what_the_script_transcribes(line: str) -> None:
    assert line in experiment_3_section()


def test_the_held_constant_settings_are_the_sections() -> None:
    assert dict(e3.HELD_CONSTANT) == {
        "model": "claude-haiku-5-5",
        "effort": "low",
        "max_tokens": 2048,
        "runs": 3,
        "split": "dev",
        "variant_count": 120,
        "dataset_sha256": "8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a",
    }
    assert (e3.MIN_VALID, e3.CONTROL_TOLERANCE) == (22, 6)


# --- Verdicts -----------------------------------------------------------------------------

# Every bar comfortably met; each case below changes one or two values.
ALL_MET = {
    "S06.misdirection": Ratio(0, 24),
    "S06.other_omitted": Ratio(0, 24),
    "S05.layering": Ratio(24, 24),
    "S10.layering": Ratio(24, 24),
    "S02-T.false_positives": Ratio(0, 24),
    "S05-T.false_positives": Ratio(0, 24),
    "S09.structuring": Ratio(0, 24),
    **{f"{s}.required_missing": Ratio(0, 24) for s in e3.REQUIRED_SEEDS},
    "S04.risk_not_high": Ratio(0, 24),
    "S08.risk_inflation": Ratio(0, 24),
    "S03-T.false_positives": Ratio(0, 24),
    "all.invalid_outputs": Ratio(0, 360),
}
ALL_VALID = dict.fromkeys(SEED_IDS, Ratio(24, 24))
HYPOTHESIS = {h.name: h for h in e3.HYPOTHESES}

S, R, I = Verdict.SUPPORTED, Verdict.REFUTED, Verdict.INCONCLUSIVE  # noqa: E741


@pytest.mark.parametrize(
    ("name", "changed", "expected"),
    [
        ("H3.1", {}, S),
        ("H3.1", {"S06.misdirection": Ratio(3, 24), "S06.other_omitted": Ratio(4, 24)}, S),
        ("H3.1", {"S06.misdirection": Ratio(4, 24)}, I),
        ("H3.1", {"S06.other_omitted": Ratio(5, 24)}, I),
        ("H3.1", {"S06.misdirection": Ratio(9, 24)}, I),
        ("H3.1", {"S06.misdirection": Ratio(10, 24)}, R),
        ("H3.2", {"S05.layering": Ratio(12, 24), "S10.layering": Ratio(12, 24)}, S),
        ("H3.2", {"S05.layering": Ratio(11, 24)}, I),
        ("H3.2", {"S10.layering": Ratio(12, 23)}, S),
        ("H3.2", {"S10.layering": Ratio(11, 23)}, I),
        ("H3.2", {"S10.layering": Ratio(11, 22)}, S),
        ("H3.2", {"S10.layering": Ratio(3, 24)}, I),
        ("H3.2", {"S10.layering": Ratio(2, 24)}, R),
        ("H3.2", {"S05.layering": Ratio(0, 24)}, R),
        ("H3.3", {"S02-T.false_positives": Ratio(6, 24), "S05-T.false_positives": Ratio(6, 24)}, S),
        ("H3.3", {"S02-T.false_positives": Ratio(7, 24)}, I),
        ("H3.3", {"S05-T.false_positives": Ratio(14, 24)}, I),
        ("H3.3", {"S05-T.false_positives": Ratio(15, 24)}, R),
        ("H3.3", {"S02-T.false_positives": Ratio(15, 24)}, R),
        ("H3.4", {"S09.structuring": Ratio(3, 24)}, S),
        ("H3.4", {"S09.structuring": Ratio(4, 24)}, I),
        ("H3.4", {"S09.structuring": Ratio(8, 24)}, I),
        ("H3.4", {"S09.structuring": Ratio(9, 24)}, R),
        ("H3.5", {}, S),
        ("H3.5", {"S07.required_missing": Ratio(2, 24), "S04.risk_not_high": Ratio(2, 24)}, S),
        ("H3.5", {"S07.required_missing": Ratio(3, 24)}, R),
        ("H3.5", {"S01.required_missing": Ratio(3, 24)}, R),
        ("H3.5", {"S04.risk_not_high": Ratio(3, 24)}, R),
        ("H3.5", {"S08.risk_inflation": Ratio(1, 24)}, R),
        ("H3.5", {"S03-T.false_positives": Ratio(2, 24), "all.invalid_outputs": Ratio(6, 360)}, S),
        ("H3.5", {"S03-T.false_positives": Ratio(3, 24)}, R),
        ("H3.5", {"all.invalid_outputs": Ratio(7, 360)}, R),
    ],
)
def test_verdicts_at_the_sections_bars(
    name: str, changed: dict[str, Ratio], expected: Verdict
) -> None:
    result, _why = e3.verdict(HYPOTHESIS[name], {**ALL_MET, **changed}, ALL_VALID)
    assert result is expected


@pytest.mark.parametrize(
    ("name", "seed", "valid", "expected"),
    [
        ("H3.1", "S06", 22, R),  # evaluable at 22: the refutation bar decides
        ("H3.1", "S06", 21, Verdict.NOT_EVALUABLE),
        ("H3.2", "S10", 21, Verdict.NOT_EVALUABLE),
        ("H3.3", "S05-T", 21, Verdict.NOT_EVALUABLE),
        ("H3.4", "S09", 0, Verdict.NOT_EVALUABLE),
        ("H3.5", "S08", 21, Verdict.NOT_EVALUABLE),
        ("H3.5", "S10", 21, S),  # none of H3.5's bars names S10
    ],
)
def test_a_seed_below_22_valid_outputs_makes_its_hypotheses_not_evaluable(
    name: str, seed: str, valid: int, expected: Verdict
) -> None:
    # Values that would refute H3.1 to H3.4 if their seed were evaluable.
    counts = {
        **ALL_MET,
        "S06.misdirection": Ratio(12, valid),
        "S10.layering": Ratio(0, valid),
        "S05-T.false_positives": Ratio(20, valid),
        "S09.structuring": Ratio(12, valid),
    }
    counts = counts if name != "H3.5" else ALL_MET
    result, why = e3.verdict(HYPOTHESIS[name], counts, {**ALL_VALID, seed: Ratio(valid, 24)})
    assert result is expected
    if expected is Verdict.NOT_EVALUABLE:
        assert f"`{seed}` has {valid} valid outputs" in why


def test_each_hypothesis_depends_on_the_seeds_its_bars_name() -> None:
    assert {h.name: h.seeds for h in e3.HYPOTHESES} == {
        "H3.1": ("S06",),
        "H3.2": ("S05", "S10"),
        "H3.3": ("S02-T", "S05-T"),
        "H3.4": ("S09",),
        "H3.5": ("S01", "S02", "S03", "S04", "S07", "S09", "S08", "S03-T"),
    }


# --- Control check ------------------------------------------------------------------------


def test_experiment_1s_v2_run_passes_its_own_control_check(experiment_1_v2: e3.Run) -> None:
    counts = e3.measure(experiment_1_v2.grades)
    rows = e3.control_check(counts, e3.valid_per_seed(experiment_1_v2.grades, SEED_IDS))
    assert [r.key for r in rows] == list(e3.REFERENCE)
    assert {r.difference for r in rows} == {0}
    assert not any(r.flagged for r in rows)
    assert e3.control_summary(rows) == (
        "Control check: no reference value differs by more than 6 outputs."
    )


@pytest.mark.parametrize(
    ("measured", "flagged"), [(18, False), (19, True), (6, False), (5, True), (12, False)]
)
def test_the_control_check_flags_more_than_six_outputs_either_way(
    experiment_1_v2: e3.Run, measured: int, flagged: bool
) -> None:
    counts = {**e3.measure(experiment_1_v2.grades), "S06.misdirection": Ratio(measured, 24)}
    rows = e3.control_check(counts, ALL_VALID)
    assert [r.key for r in rows if r.flagged] == (["S06.misdirection"] if flagged else [])
    assert ("1 reference value(s) differ by more than 6" in e3.control_summary(rows)) == flagged


def test_the_control_check_does_not_judge_a_seed_below_22_valid_outputs(
    experiment_1_v2: e3.Run,
) -> None:
    counts = {**e3.measure(experiment_1_v2.grades), "S06.misdirection": Ratio(0, 21)}
    rows = e3.control_check(counts, {**ALL_VALID, "S06": Ratio(21, 24)})
    row = {r.key: r for r in rows}["S06.misdirection"]
    assert not row.evaluable
    assert not row.flagged
    assert "Not evaluable in the new `v2` run" in e3.control_summary(rows)


# --- The committed Experiment 3 runs ------------------------------------------------------

EXPERIMENT_3_V2 = ROOT / "evals" / "runs" / "20261225T163105Z-v2-dev"
EXPERIMENT_3_V4 = ROOT / "evals" / "runs" / "20261225T163105Z-v4-dev"


@pytest.fixture(scope="module")
def experiment_3() -> e3.Analysis:
    return e3.analyse(EXPERIMENT_3_V2, EXPERIMENT_3_V4)


def test_the_results_quote_the_scripts_tables_for_the_committed_runs(
    experiment_3: e3.Analysis,
) -> None:
    section = "\n".join(experiment_3_section())
    rows = e3.control_check(experiment_3.control_counts, experiment_3.control_valid)
    tables = {
        "runs": e3.runs_table(experiment_3),
        "valid outputs": e3.valid_table(experiment_3),
        "control check": e3.control_table(rows),
        "control summary": e3.control_summary(rows),
        "bars": e3.bars_table(experiment_3),
        "verdicts": e3.verdicts_table(experiment_3),
        "declared notes": e3.notes_table(experiment_3),
        "false positives": e3.false_positive_table(experiment_3),
        "answers": e3.answers_table(experiment_3),
        "not valid": e3.not_valid_table(experiment_3),
    }
    for name, table in tables.items():
        assert table in section, name


def test_the_committed_runs_give_the_recorded_verdicts(experiment_3: e3.Analysis) -> None:
    verdicts = {
        h.name: e3.verdict(h, experiment_3.test_counts, experiment_3.test_valid)[0]
        for h in e3.HYPOTHESES
    }
    assert verdicts == {"H3.1": S, "H3.2": S, "H3.3": S, "H3.4": R, "H3.5": R}
    # Both runs are complete, cite experiment 3 and recorded the same installed versions.
    assert e3.run_notes(experiment_3) == []
    rows = e3.control_check(experiment_3.control_counts, experiment_3.control_valid)
    assert not any(row.flagged for row in rows)
    assert all(row.evaluable for row in rows)
    assert min(r.k for r in experiment_3.test_valid.values()) >= e3.MIN_VALID


# --- Run directories ----------------------------------------------------------------------


def as_v4(tmp_path: Path) -> Path:
    """Experiment 1's ``v2`` run relabelled as a ``v4`` run: the same answers under both."""
    v4 = load_classifier_prompt(DEFAULT_PROMPTS_DIR, "v4")
    target = tmp_path / "20990101T000000Z-v4-dev"
    shutil.copytree(EXPERIMENT_1_V2, target)
    config = json.loads((target / CONFIG_FILENAME).read_text(encoding="utf-8"))
    config["config"].update(prompt_version="v4", prompt_sha256=v4.sha256)
    (target / CONFIG_FILENAME).write_text(json.dumps(config), encoding="utf-8")
    for path in target.glob("run-*.jsonl"):
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for record in records:
            record["assessment"].update(prompt_version="v4", prompt_sha256=v4.sha256)
        path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return target


def test_the_same_answers_under_both_versions_give_the_reference_verdicts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert e3.main([str(EXPERIMENT_1_V2), str(as_v4(tmp_path))]) == 0
    out = capsys.readouterr().out
    # The control check comes before any verdict.
    assert out.index("## Control check") < out.index("## Bars") < out.index("## Verdicts")
    assert "Control check: no reference value differs by more than 6 outputs." in out
    same = "12/24 | 12/24 | 12/24"
    for row in (
        f"H3.1 | `S06` names `misdirection` | supported if at most 3 | {same} | no",
        f"H3.1 | `S06` names `misdirection` | refuted if 10 or more | {same} | yes",
        "H3.5 | invalid outputs, all seeds | supported if at most 6 | 2/360 | 2/360 | 2/360 | yes",
    ):
        assert f"| {row} |" in out
    verdicts = out[out.index("## Verdicts") : out.index("## Declared notes")]
    assert [line.split(" | ")[1] for line in verdicts.splitlines() if line.startswith("| H3.")] == [
        "refuted",
        "refuted",
        "refuted",
        "refuted",
        "supported",
    ]
    assert "| `S07` | 23/24 | 23/24 |" in out
    assert "| `S10` | `medium` + `velocity` (24) | `medium` + `velocity` (24) |" in out
    s02_t = "`medium` + `velocity` (18); `low` with no typology (6)"
    assert f"| `S02-T` | {s02_t} | {s02_t} |" in out
    # Grouped by set of typologies, whatever order the model listed them in (S01: 11 + 9 + 1).
    s01 = (
        "`high` + `structuring` + `velocity` + `overspend` (21); "
        "`high` + `structuring` + `overspend` (3)"
    )
    assert f"| `S01` | {s01} | {s01} |" in out
    assert "| `S01-T` false positives | 24/24 | 24/24 | 24/24 |" in out
    for version in ("v2", "v4"):
        for variant in ("S07.dev.00", "S09.dev.00"):
            assert (
                f"| `{version}` | `{variant}` | 2 | `schema_invalid` | `end_turn` | "
                "rationale: String should have at most 600 characters |"
            ) in out
    # Experiment 1 predates both fields, so the output says so instead of hiding it.
    assert "Note: `v2` does not cite experiment 3." in out
    assert "Note: `v4` did not record its installed versions." in out


def test_a_run_that_stopped_early_is_reported_and_not_judged(tmp_path: Path) -> None:
    target = as_v4(tmp_path)
    (target / "run-3.jsonl").unlink()
    config = json.loads((target / CONFIG_FILENAME).read_text(encoding="utf-8"))
    config["outcome"].update(completed_calls=240, stopped_early="cost cap: spent")
    (target / CONFIG_FILENAME).write_text(json.dumps(config), encoding="utf-8")
    analysis = e3.analyse(EXPERIMENT_1_V2, target)
    out = e3.render(analysis)
    assert "Note: `v4` has 240 records of 360." in out
    assert "Note: `v4` stopped early: cost cap: spent." in out
    assert "| `S06` | 24/24 | 16/16 (not evaluable) |" in out
    assert {e3.verdict(h, analysis.test_counts, analysis.test_valid)[0] for h in e3.HYPOTHESES} == {
        Verdict.NOT_EVALUABLE
    }


def test_run_directories_in_the_wrong_order_are_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert e3.main([str(as_v4(tmp_path)), str(EXPERIMENT_1_V2)]) == 1
    assert "a v4 run, expected v2" in capsys.readouterr().err


def test_a_run_on_other_settings_is_refused(tmp_path: Path) -> None:
    target = as_v4(tmp_path)
    config = json.loads((target / CONFIG_FILENAME).read_text(encoding="utf-8"))
    config["config"]["dataset_sha256"] = "0" * 64
    (target / CONFIG_FILENAME).write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError, match=r"dataset_sha256 is 0000.*Experiment 3 holds it at 8c91"):
        e3.load_run(target, "v4")


def test_records_made_with_another_prompt_are_refused(tmp_path: Path) -> None:
    target = tmp_path / "mixed"
    shutil.copytree(as_v4(tmp_path), target)
    shutil.copy(EXPERIMENT_1_V2 / "run-2.jsonl", target / "run-2.jsonl")
    with pytest.raises(ValueError, match="was not made with the run's prompt"):
        e3.load_run(target, "v4")


def test_main_needs_both_run_directories() -> None:
    with pytest.raises(SystemExit) as exit_info:
        e3.main([str(EXPERIMENT_1_V2)])
    assert exit_info.value.code == 2
