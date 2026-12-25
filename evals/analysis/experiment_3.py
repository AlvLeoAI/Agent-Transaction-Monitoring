"""Experiment 3: every H3.1 to H3.5 bar, the control check and the verdicts.

Offline, no API calls. Reads a ``v2`` (control) and a ``v4`` (under test) run directory and
applies the counting rule of ``docs/eval/experiment-hypotheses.md`` (Experiment 3)::

    uv run python -m evals.analysis.experiment_3 evals/runs/<v2 run> evals/runs/<v4 run>

Every count comes from the code graders in ``evals/graders.py``, over valid outputs only.
The bars, the refutation bars and the reference values (Experiment 1's ``v2`` run) are
transcribed from the section; tests check them against the section's text and against the
committed Experiment 1 run.

Where the section leaves a choice, this script reads it as follows:

- Every bar is a bar for ``v4``, so a hypothesis depends on the ``v4`` outputs of the seeds
  its bars name. It is not evaluable when one of those seeds has fewer than 22 valid ``v4``
  outputs, whatever its other bars show.
- The control check is about the new ``v2`` run, so a reference value is not evaluable
  there when its seed has fewer than 22 valid ``v2`` outputs.
- "Invalid outputs" is the report's invalid-output count (schema-invalid, truncated and
  unexpected-stop outputs; refusals and API errors are counted under their own status). It
  is taken over every record, so it adds no seed to H3.5.
- "At least half of the valid outputs" is ``2 * count >= valid``.
- The control check compares counts of outputs, not rates.
"""

import argparse
import sys
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Final

from agent_transaction_monitoring.assessment import RiskLevel, Typology, ValidationStatus
from evals import graders
from evals.generators import Split
from evals.graders import CaseGrade, Ratio
from evals.records import (
    CONFIG_FILENAME,
    DEPENDENCY_DISTRIBUTIONS,
    EvalRecord,
    RunSummary,
    read_records,
    run_filename,
)
from evals.seeds import Seed, load_seeds

CONTROL_VERSION: Final = "v2"
TEST_VERSION: Final = "v4"
EXPERIMENT: Final = "3"
MIN_VALID: Final = 22  # a seed with fewer valid outputs is not evaluable
CONTROL_TOLERANCE: Final = 6  # outputs: a larger difference from Experiment 1 is reported

# What the section holds constant. A run that differs on any of these is refused.
DATASET_SHA256: Final = "8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a"
HELD_CONSTANT: Final[Mapping[str, object]] = MappingProxyType(
    {
        "model": "claude-haiku-5-5",
        "effort": "low",
        "max_tokens": 2048,
        "runs": 3,
        "split": Split.DEV,
        "variant_count": 120,
        "dataset_sha256": DATASET_SHA256,
    }
)

Counter_ = Callable[[Sequence[CaseGrade]], int]


# --- Measures -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Measure:
    """One counted value. ``seed_id`` None means it is counted over every record."""

    key: str
    label: str
    seed_id: str | None
    count: Counter_  # over the seed's valid grades, or over every grade when seed_id is None


def _names(typology: Typology) -> Counter_:
    def count(valid: Sequence[CaseGrade]) -> int:
        return sum(1 for g in valid if typology in (g.predicted_typologies or ()))

    return count


def _omits(typology: Typology) -> Counter_:
    def count(valid: Sequence[CaseGrade]) -> int:
        return sum(1 for g in valid if typology not in (g.predicted_typologies or ()))

    return count


def _risk_is(level: RiskLevel) -> Counter_:
    def count(valid: Sequence[CaseGrade]) -> int:
        return sum(1 for g in valid if g.predicted_risk is level)

    return count


def _risk_is_not(level: RiskLevel) -> Counter_:
    def count(valid: Sequence[CaseGrade]) -> int:
        return sum(1 for g in valid if g.predicted_risk is not level)

    return count


def _false_positives(valid: Sequence[CaseGrade]) -> int:
    return sum(1 for g in valid if graders.is_false_positive(g))


def _required_missing(valid: Sequence[CaseGrade]) -> int:
    return sum(1 for g in valid if g.required_missing)


def _risk_inflation(valid: Sequence[CaseGrade]) -> int:
    return graders.s08_risk_inflation(valid).k


def _invalid_outputs(grades: Sequence[CaseGrade]) -> int:
    return graders.invalid_output_rate(grades).k


# The seeds whose required typology H3.5 guards.
REQUIRED_SEEDS: Final = ("S01", "S02", "S03", "S04", "S07", "S09")

MEASURES: Final[tuple[Measure, ...]] = (
    Measure("S06.misdirection", "`S06` names `misdirection`", "S06", _names(Typology.MISDIRECTION)),
    Measure("S06.other_omitted", "`S06` omits `other`", "S06", _omits(Typology.OTHER)),
    Measure("S05.layering", "`S05` names `layering`", "S05", _names(Typology.LAYERING)),
    Measure("S10.layering", "`S10` names `layering`", "S10", _names(Typology.LAYERING)),
    Measure("S02-T.false_positives", "`S02-T` false positives", "S02-T", _false_positives),
    Measure("S05-T.false_positives", "`S05-T` false positives", "S05-T", _false_positives),
    Measure("S09.structuring", "`S09` names `structuring`", "S09", _names(Typology.STRUCTURING)),
    *(
        Measure(
            f"{s}.required_missing", f"`{s}` misses its required typology", s, _required_missing
        )
        for s in REQUIRED_SEEDS
    ),
    Measure("S04.risk_not_high", "`S04` risk is not `high`", "S04", _risk_is_not(RiskLevel.HIGH)),
    Measure("S08.risk_inflation", "`S08` risk inflation", "S08", _risk_inflation),
    Measure("S03-T.false_positives", "`S03-T` false positives", "S03-T", _false_positives),
    Measure("all.invalid_outputs", "invalid outputs, all seeds", None, _invalid_outputs),
    # Declared notes: reported, never part of a bar or of the control check.
    Measure("S03.risk_high", "`S03` risk is `high`", "S03", _risk_is(RiskLevel.HIGH)),
    Measure("S06.risk_high", "`S06` risk is `high`", "S06", _risk_is(RiskLevel.HIGH)),
    Measure("S01-T.false_positives", "`S01-T` false positives", "S01-T", _false_positives),
    Measure(
        "S01-T.structuring", "`S01-T` names `structuring`", "S01-T", _names(Typology.STRUCTURING)
    ),
)
MEASURE: Final[Mapping[str, Measure]] = MappingProxyType({m.key: m for m in MEASURES})


@dataclass(frozen=True)
class Reference:
    """A value the section quotes from Experiment 1's ``v2`` run; ``of`` when it states one."""

    count: int
    of: int | None = None

    def __str__(self) -> str:
        return str(self.count) if self.of is None else f"{self.count}/{self.of}"


# "Reference values are Experiment 1's `v2` run": the ones the hypotheses quote, which are
# also the ones the control check covers.
REFERENCE: Final[Mapping[str, Reference]] = MappingProxyType(
    {
        "S06.misdirection": Reference(12, 24),
        "S06.other_omitted": Reference(12, 24),
        "S05.layering": Reference(0, 24),
        "S10.layering": Reference(0, 24),
        "S02-T.false_positives": Reference(18, 24),
        "S05-T.false_positives": Reference(21, 24),
        "S09.structuring": Reference(12, 23),
        **{f"{s}.required_missing": Reference(0) for s in REQUIRED_SEEDS},
        "S04.risk_not_high": Reference(0),
        "S08.risk_inflation": Reference(0, 24),
        "S03-T.false_positives": Reference(0, 24),
        "all.invalid_outputs": Reference(2, 360),
    }
)
# The values the declared notes quote (out of scope; secondary observation).
NOTE_REFERENCE: Final[Mapping[str, Reference]] = MappingProxyType(
    {
        "S03.risk_high": Reference(17, 24),
        "S06.risk_high": Reference(18, 24),
        "S01-T.false_positives": Reference(24, 24),
        "S01-T.structuring": Reference(24, 24),
    }
)


def measure(grades: Sequence[CaseGrade]) -> dict[str, Ratio]:
    """Every measure of one run: its count over the seed's valid outputs (or every record)."""
    seeds = graders.by_seed(grades)
    out: dict[str, Ratio] = {}
    for m in MEASURES:
        if m.seed_id is None:
            out[m.key] = Ratio(m.count(grades), len(grades))
        else:
            valid = [g for g in seeds.get(m.seed_id, []) if g.graded]
            out[m.key] = Ratio(m.count(valid), len(valid))
    return out


def valid_per_seed(grades: Sequence[CaseGrade], seed_ids: Sequence[str]) -> dict[str, Ratio]:
    """Per seed: valid outputs over recorded outputs. A seed with no record is 0/0."""
    seeds = graders.by_seed(grades)
    return {
        s: Ratio(sum(1 for g in seeds.get(s, []) if g.graded), len(seeds.get(s, [])))
        for s in seed_ids
    }


# --- Bars and verdicts --------------------------------------------------------------------


@dataclass(frozen=True)
class Bar:
    measure: str
    text: str  # the bar as the section words it
    met: Callable[[Ratio], bool]


def _at_most(limit: int) -> Callable[[Ratio], bool]:
    return lambda r: r.k <= limit


def _at_least(limit: int) -> Callable[[Ratio], bool]:
    return lambda r: r.k >= limit


def _at_least_half(r: Ratio) -> bool:
    return 2 * r.k >= r.n


@dataclass(frozen=True)
class Hypothesis:
    name: str
    title: str
    support: tuple[Bar, ...]  # supported only if every one is met
    refute: tuple[Bar, ...] = ()  # refuted if any is met
    a_missed_bar_refutes: bool = False  # H3.5: "Refuted if any is missed"

    @property
    def seeds(self) -> tuple[str, ...]:
        """The seeds its bars name, in the order the bars list them."""
        named = (MEASURE[b.measure].seed_id for b in (*self.support, *self.refute))
        return tuple(dict.fromkeys(s for s in named if s is not None))


HALF: Final = "at least half of the valid outputs"

HYPOTHESES: Final[tuple[Hypothesis, ...]] = (
    Hypothesis(
        "H3.1",
        "`S06`, no mandate",
        support=(
            Bar("S06.misdirection", "at most 3", _at_most(3)),
            Bar("S06.other_omitted", "at most 4", _at_most(4)),
        ),
        refute=(Bar("S06.misdirection", "10 or more", _at_least(10)),),
    ),
    Hypothesis(
        "H3.2",
        "`layering` is named",
        support=(
            Bar("S05.layering", HALF, _at_least_half),
            Bar("S10.layering", HALF, _at_least_half),
        ),
        refute=(
            Bar("S05.layering", "2 or fewer", _at_most(2)),
            Bar("S10.layering", "2 or fewer", _at_most(2)),
        ),
    ),
    Hypothesis(
        "H3.3",
        "volume false positives",
        support=(
            Bar("S02-T.false_positives", "at most 6", _at_most(6)),
            Bar("S05-T.false_positives", "at most 6", _at_most(6)),
        ),
        refute=(
            Bar("S02-T.false_positives", "15 or more", _at_least(15)),
            Bar("S05-T.false_positives", "15 or more", _at_least(15)),
        ),
    ),
    Hypothesis(
        "H3.4",
        "`S09`, `velocity` is not `structuring`",
        support=(Bar("S09.structuring", "at most 3", _at_most(3)),),
        refute=(Bar("S09.structuring", "9 or more", _at_least(9)),),
    ),
    Hypothesis(
        "H3.5",
        "no regression",
        support=(
            *(
                Bar(f"{s}.required_missing", "at most 2 misses", _at_most(2))
                for s in REQUIRED_SEEDS
            ),
            Bar("S04.risk_not_high", "at most 2 misses", _at_most(2)),
            Bar("S08.risk_inflation", "0", _at_most(0)),
            Bar("S03-T.false_positives", "at most 2", _at_most(2)),
            Bar("all.invalid_outputs", "at most 6", _at_most(6)),
        ),
        a_missed_bar_refutes=True,
    ),
)


class Verdict(StrEnum):
    SUPPORTED = "supported"
    REFUTED = "refuted"
    INCONCLUSIVE = "inconclusive"
    NOT_EVALUABLE = "not evaluable"


def frac(r: Ratio) -> str:
    return f"{r.k}/{r.n}"


def _describe(bars: Sequence[Bar], counts: Mapping[str, Ratio]) -> str:
    return "; ".join(
        f"{MEASURE[b.measure].label}: {frac(counts[b.measure])}, bar {b.text}" for b in bars
    )


def verdict(
    h: Hypothesis, counts: Mapping[str, Ratio], valid: Mapping[str, Ratio]
) -> tuple[Verdict, str]:
    """The section's counting rule: not evaluable, then refuted, then supported."""
    short = [s for s in h.seeds if valid[s].k < MIN_VALID]
    if short:
        why = "; ".join(
            f"`{s}` has {valid[s].k} valid outputs, fewer than {MIN_VALID}" for s in short
        )
        return Verdict.NOT_EVALUABLE, why
    refuting = [b for b in h.refute if b.met(counts[b.measure])]
    if refuting:
        return Verdict.REFUTED, "refutation bar met: " + _describe(refuting, counts)
    missed = [b for b in h.support if not b.met(counts[b.measure])]
    if not missed:
        return Verdict.SUPPORTED, "every bar met"
    if h.a_missed_bar_refutes:
        return Verdict.REFUTED, "bar missed: " + _describe(missed, counts)
    return Verdict.INCONCLUSIVE, "no refutation bar met; bar missed: " + _describe(missed, counts)


@dataclass(frozen=True)
class ControlRow:
    key: str
    reference: Reference
    measured: Ratio
    evaluable: bool  # the seed has at least MIN_VALID valid outputs in the new v2 run

    @property
    def difference(self) -> int:
        return self.measured.k - self.reference.count

    @property
    def flagged(self) -> bool:
        return self.evaluable and abs(self.difference) > CONTROL_TOLERANCE


def control_check(counts: Mapping[str, Ratio], valid: Mapping[str, Ratio]) -> list[ControlRow]:
    """The new ``v2`` run against every reference value the hypotheses quote."""
    rows = []
    for key, reference in REFERENCE.items():
        seed_id = MEASURE[key].seed_id
        evaluable = seed_id is None or valid[seed_id].k >= MIN_VALID
        rows.append(ControlRow(key, reference, counts[key], evaluable))
    return rows


# --- Runs ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Run:
    directory: Path
    summary: RunSummary
    records: tuple[EvalRecord, ...]
    grades: tuple[CaseGrade, ...]


def load_run(run_dir: Path, version: str, seeds: Mapping[str, Seed] | None = None) -> Run:
    """A run directory made with prompt ``version`` under the section's held-constant settings."""
    seeds = seeds if seeds is not None else {s.seed_id: s for s in load_seeds()}
    summary = RunSummary.model_validate_json((run_dir / CONFIG_FILENAME).read_bytes())
    config = summary.config
    if config.prompt_version != version:
        raise ValueError(f"{run_dir.name}: a {config.prompt_version} run, expected {version}")
    for field, expected in HELD_CONSTANT.items():
        if getattr(config, field) != expected:
            raise ValueError(
                f"{run_dir.name}: {field} is {getattr(config, field)}, "
                f"Experiment 3 holds it at {expected}"
            )
    paths = [run_dir / run_filename(r) for r in range(1, config.runs + 1)]
    records = tuple(read_records(p for p in paths if p.exists()))
    for record in records:
        a = record.assessment
        if (a.prompt_version, a.prompt_sha256) != (config.prompt_version, config.prompt_sha256):
            raise ValueError(
                f"{run_dir.name}: {record.variant_id} run {record.run} "
                "was not made with the run's prompt"
            )
        if record.split is not Split.DEV:
            raise ValueError(f"{run_dir.name}: {record.variant_id} is not a dev variant")
    return Run(run_dir, summary, records, tuple(graders.grade_all(records, seeds)))


@dataclass(frozen=True)
class Analysis:
    control: Run
    test: Run
    seeds: Mapping[str, Seed]
    control_counts: Mapping[str, Ratio]
    test_counts: Mapping[str, Ratio]
    control_valid: Mapping[str, Ratio]
    test_valid: Mapping[str, Ratio]


def analyse(control_dir: Path, test_dir: Path) -> Analysis:
    seeds = {s.seed_id: s for s in load_seeds()}
    control = load_run(control_dir, CONTROL_VERSION, seeds)
    test = load_run(test_dir, TEST_VERSION, seeds)
    seed_ids = sorted(seeds)
    return Analysis(
        control=control,
        test=test,
        seeds=seeds,
        control_counts=measure(control.grades),
        test_counts=measure(test.grades),
        control_valid=valid_per_seed(control.grades, seed_ids),
        test_valid=valid_per_seed(test.grades, seed_ids),
    )


# --- Output -------------------------------------------------------------------------------


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def _yes(flag: bool) -> str:
    return "yes" if flag else "no"


def _statuses(run: Run) -> str:
    counts = graders.status_counts(run.grades)
    return ", ".join(f"{counts[s]} `{s.value}`" for s in ValidationStatus if counts[s]) or "none"


def _dependencies(run: Run) -> str:
    deps = run.summary.config.dependencies
    if deps is None:
        return "not recorded"
    return ", ".join(f"`{name}` {getattr(deps, f)}" for f, name in DEPENDENCY_DISTRIBUTIONS.items())


def _hypotheses(run: Run) -> str:
    ref = run.summary.config.hypotheses
    experiment = "no experiment id" if ref.experiment is None else f"experiment {ref.experiment}"
    return f"{experiment} at `{ref.commit}` (committed {ref.committed_at.isoformat()})"


def _calls(run: Run) -> str:
    if not run.records:
        return "none recorded"
    times = [r.assessment.created_at.astimezone(UTC) for r in run.records]
    stamp = "%Y-%m-%dT%H:%M:%SZ"
    return f"{min(times).strftime(stamp)} to {max(times).strftime(stamp)}"


def _cost(run: Run) -> str:
    cost = graders.cost_summary(run.grades)
    return (
        f"{cost.total_micro_usd:,} "
        f"(per call: mean {cost.mean_micro_usd:.1f}, p95 {cost.p95_micro_usd:,}; "
        f"cap {run.summary.config.max_cost_micro_usd:,})"
    )


def runs_table(a: Analysis) -> str:
    def row(name: str, value: Callable[[Run], str]) -> list[str]:
        return [name, value(a.control), value(a.test)]

    return _table(
        ["", f"`{CONTROL_VERSION}` (control)", f"`{TEST_VERSION}` (under test)"],
        [
            row("Run directory", lambda r: f"`{r.directory.name}`"),
            row("Prompt SHA-256", lambda r: f"`{r.summary.config.prompt_sha256}`"),
            row("Hypotheses cited", _hypotheses),
            row("Installed versions", _dependencies),
            row(
                "Calls completed",
                lambda r: (
                    f"{r.summary.outcome.completed_calls} of {r.summary.config.planned_calls}"
                ),
            ),
            row("Stopped early", lambda r: r.summary.outcome.stopped_early or "no"),
            row("First to last call (UTC)", _calls),
            row("Validation statuses", _statuses),
            row("Cost (micro-USD)", _cost),
        ],
    )


def run_notes(a: Analysis) -> list[str]:
    """Anything about the two runs that the section's design does not expect."""
    notes = []
    for label, run in ((CONTROL_VERSION, a.control), (TEST_VERSION, a.test)):
        config, outcome = run.summary.config, run.summary.outcome
        if len(run.records) != config.planned_calls:
            notes.append(f"`{label}` has {len(run.records)} records of {config.planned_calls}.")
        if outcome.stopped_early is not None:
            notes.append(f"`{label}` stopped early: {outcome.stopped_early}.")
        if config.hypotheses.experiment != EXPERIMENT:
            notes.append(f"`{label}` does not cite experiment {EXPERIMENT}.")
        if config.dependencies is None:
            notes.append(f"`{label}` did not record its installed versions.")
    if a.control.summary.config.dependencies != a.test.summary.config.dependencies:
        notes.append("The two runs did not record the same installed versions.")
    if a.control.summary.config.hypotheses.commit != a.test.summary.config.hypotheses.commit:
        notes.append("The two runs cite different hypotheses commits.")
    return notes


def valid_table(a: Analysis) -> str:
    def cell(r: Ratio) -> str:
        return frac(r) if r.k >= MIN_VALID else f"{frac(r)} (not evaluable)"

    return _table(
        ["seed", f"`{CONTROL_VERSION}` valid", f"`{TEST_VERSION}` valid"],
        [[f"`{s}`", cell(a.control_valid[s]), cell(a.test_valid[s])] for s in sorted(a.seeds)],
    )


def control_table(rows: Sequence[ControlRow]) -> str:
    def difference(row: ControlRow) -> list[str]:
        if not row.evaluable:
            return ["not evaluable", "not evaluable"]
        return [f"{row.difference:+d}", _yes(row.flagged)]

    return _table(
        [
            "reference value",
            "Experiment 1 `v2`",
            f"new `{CONTROL_VERSION}`",
            "difference",
            f"more than {CONTROL_TOLERANCE}",
        ],
        [[MEASURE[r.key].label, str(r.reference), frac(r.measured), *difference(r)] for r in rows],
    )


def control_summary(rows: Sequence[ControlRow]) -> str:
    flagged = [MEASURE[r.key].label for r in rows if r.flagged]
    unknown = [MEASURE[r.key].label for r in rows if not r.evaluable]
    out = (
        f"Control check: {len(flagged)} reference value(s) differ by more than "
        f"{CONTROL_TOLERANCE} outputs: {', '.join(flagged)}."
        if flagged
        else f"Control check: no reference value differs by more than {CONTROL_TOLERANCE} outputs."
    )
    if unknown:
        out += f" Not evaluable in the new `{CONTROL_VERSION}` run: {', '.join(unknown)}."
    return out


def bars_table(a: Analysis) -> str:
    rows = []
    for h in HYPOTHESES:
        for kind, bars in (("supported if", h.support), ("refuted if", h.refute)):
            for b in bars:
                rows.append(
                    [
                        h.name,
                        MEASURE[b.measure].label,
                        f"{kind} {b.text}",
                        str(REFERENCE[b.measure]),
                        frac(a.control_counts[b.measure]),
                        frac(a.test_counts[b.measure]),
                        _yes(b.met(a.test_counts[b.measure])),
                    ]
                )
    return _table(
        [
            "hypothesis",
            "value",
            "bar",
            "Experiment 1 `v2`",
            f"new `{CONTROL_VERSION}`",
            f"`{TEST_VERSION}`",
            f"bar met by `{TEST_VERSION}`",
        ],
        rows,
    )


def verdicts_table(a: Analysis) -> str:
    rows = []
    for h in HYPOTHESES:
        result, why = verdict(h, a.test_counts, a.test_valid)
        rows.append([f"{h.name} ({h.title})", result.value, why])
    return _table(["hypothesis", "verdict", "why"], rows)


def notes_table(a: Analysis) -> str:
    return _table(
        ["value", "Experiment 1 `v2`", f"new `{CONTROL_VERSION}`", f"`{TEST_VERSION}`"],
        [
            [MEASURE[key].label, str(ref), frac(a.control_counts[key]), frac(a.test_counts[key])]
            for key, ref in NOTE_REFERENCE.items()
        ],
    )


def _answers(grades: Sequence[CaseGrade]) -> str:
    """Valid outputs grouped by (risk level, set of typologies), most frequent first."""
    order = list(Typology)
    seen: Counter[tuple[str, tuple[str, ...]]] = Counter()
    for g in grades:
        if g.graded and g.predicted_risk is not None and g.predicted_typologies is not None:
            named = sorted(set(g.predicted_typologies), key=order.index)
            seen[(g.predicted_risk.value, tuple(t.value for t in named))] += 1
    parts = []
    for (risk, typologies), n in sorted(seen.items(), key=lambda item: (-item[1], item[0])):
        named_text = (
            "+ " + " + ".join(f"`{t}`" for t in typologies) if typologies else "with no typology"
        )
        parts.append(f"`{risk}` {named_text} ({n})")
    return "; ".join(parts) or "no valid output"


def answers_table(a: Analysis) -> str:
    """Per seed: every answer of each version, typologies in the vocabulary's order."""
    control, test = graders.by_seed(a.control.grades), graders.by_seed(a.test.grades)
    return _table(
        ["seed", f"`{CONTROL_VERSION}` answers", f"`{TEST_VERSION}` answers"],
        [
            [f"`{s}`", _answers(control.get(s, [])), _answers(test.get(s, []))]
            for s in sorted(a.seeds)
        ],
    )


def false_positive_table(a: Analysis) -> str:
    """Every negative control: valid outputs that raise risk or name any typology."""
    control, test = graders.by_seed(a.control.grades), graders.by_seed(a.test.grades)

    def cell(grades: Sequence[CaseGrade]) -> str:
        valid = [g for g in grades if g.graded]
        return f"{_false_positives(valid)}/{len(valid)}"

    controls = [s for s in sorted(a.seeds) if a.seeds[s].is_negative_control]
    return _table(
        ["negative control", f"`{CONTROL_VERSION}`", f"`{TEST_VERSION}`"],
        [[f"`{s}`", cell(control.get(s, [])), cell(test.get(s, []))] for s in controls],
    )


def not_valid_table(a: Analysis) -> str:
    """Every record of either run that is not ``valid``, with what the record says about it."""
    rows = []
    for label, run in ((CONTROL_VERSION, a.control), (TEST_VERSION, a.test)):
        for record in sorted(run.records, key=lambda r: (r.variant_id, r.run)):
            m = record.assessment
            if m.validation_status is ValidationStatus.VALID:
                continue
            detail = [*m.validation_errors]
            if m.error_type is not None:
                status = "" if m.error_status_code is None else f" ({m.error_status_code})"
                detail.append(f"{m.error_type}{status}")
            if m.refusal_category is not None:
                detail.append(f"refusal category {m.refusal_category}")
            rows.append(
                [
                    f"`{label}`",
                    f"`{record.variant_id}`",
                    str(record.run),
                    f"`{m.validation_status.value}`",
                    "none" if m.stop_reason is None else f"`{m.stop_reason}`",
                    "; ".join(detail) or "none",
                ]
            )
    if not rows:
        return "Every output of both runs is valid."
    return _table(["version", "variant", "run", "status", "stop reason", "detail"], rows)


def render(a: Analysis) -> str:
    rows = control_check(a.control_counts, a.control_valid)
    notes = run_notes(a)
    out = [
        f"# Experiment 3: `{CONTROL_VERSION}` (control) vs `{TEST_VERSION}`",
        "",
        "## Runs",
        "",
        runs_table(a),
        "",
        "Both runs: " + ", ".join(f"{k} {v}" for k, v in HELD_CONSTANT.items()) + ".",
        *(["", *(f"Note: {n}" for n in notes)] if notes else []),
        "",
        f"## Valid outputs per seed (fewer than {MIN_VALID} is not evaluable)",
        "",
        valid_table(a),
        "",
        f"## Control check (new `{CONTROL_VERSION}` run against Experiment 1's)",
        "",
        control_table(rows),
        "",
        control_summary(rows),
        "",
        f"## Bars (counts over valid outputs; bars are for `{TEST_VERSION}`)",
        "",
        bars_table(a),
        "",
        "## Verdicts",
        "",
        verdicts_table(a),
        "",
        "## Declared notes (not hypotheses)",
        "",
        notes_table(a),
        "",
        "## False positives on every negative control",
        "",
        false_positive_table(a),
        "",
        "## Answers per seed (valid outputs)",
        "",
        answers_table(a),
        "",
        "## Outputs that are not valid",
        "",
        not_valid_table(a),
    ]
    return "\n".join(out) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Experiment 3: bars, control check and verdicts from two run directories."
    )
    parser.add_argument("control_dir", type=Path, help=f"the {CONTROL_VERSION} run directory")
    parser.add_argument("test_dir", type=Path, help=f"the {TEST_VERSION} run directory")
    args = parser.parse_args(argv)
    try:
        analysis = analyse(args.control_dir, args.test_dir)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(render(analysis), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
