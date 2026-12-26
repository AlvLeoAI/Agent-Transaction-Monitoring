"""Experiment 4: H4.1 to H4.4, the selection bars, the control check and the selection.

Offline, no API calls. Reads the three run directories of prompt ``v4``, in the order A, B, C,
and applies the counting rule of ``docs/eval/experiment-hypotheses.md`` (Experiment 4)::

    uv run python -m evals.analysis.experiment_4 evals/runs/<A> evals/runs/<B> evals/runs/<C>

Every count except the thinking tokens comes from the code graders in ``evals/graders.py``,
through Experiment 3's measures, over valid outputs only. The selection bars are Experiment
3's supporting bars and are taken from ``experiment_3.HYPOTHESES``, not copied. The reference
values (Experiment 3's ``v4`` run) are transcribed from the section; tests check them against
the section's text and against the committed run.

H4.1 is measured from the exact count the API reports for each response
(``usage.output_tokens_details.thinking_tokens``, stored as ``thinking_tokens``), never from
an estimate.

Where the section leaves a choice, this script reads it as follows:

- A seed with fewer than 22 valid outputs in a configuration is not evaluable there. A bar on
  such a seed is not judged: it is neither met nor missed, and it cannot refute. A hypothesis
  left without a verdict that way is inconclusive ("anything else is inconclusive"), and its
  row names the seed.
- A configuration with any seed that is not evaluable, named by a bar or not, cannot be
  selected.
- H4.1 is counted over every valid output of A and of B, so it depends on no seed. It is not
  evaluable when the API reported no thinking token count for any valid output of A or of B:
  a missing count is not read as 0, so the share cannot be stated.
- Percentage points are compared exactly, with integers, not from rounded shares.
- H4.4's "misses any" is a bar that C misses on a seed that is evaluable in C.
- "Invalid outputs" is the report's invalid-output count (schema-invalid, truncated and
  unexpected-stop outputs; refusals and API errors are counted under their own status). It
  is taken over every record.
- "At least half of the valid outputs" is ``2 * count >= valid``.
- The control check compares counts of outputs, not rates, and covers every value the
  section quotes from Experiment 3's ``v4`` run, the two in the declared notes included. The
  text-length estimate of thinking (``134/358``) is not one of them: the section says it is
  not an exact reference.
- "Mean cost per assessment" is the report's: total cost over every record (an API error
  costs 0). Two configurations are compared on the exact quotient, not the rounded one. If
  two that meet every bar cost the same, the earlier of A, B, C is selected and the tie is
  reported.
- "Alerted variants" are the records whose assessment carries at least one alert id: the
  ones where a rule fired, which are the only ones the model sees in production.
"""

import argparse
import statistics
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from types import MappingProxyType
from typing import Final

from agent_transaction_monitoring.assessment import ValidationStatus
from evals import graders
from evals.analysis import experiment_3 as e3
from evals.analysis.experiment_3 import Bar, ControlRow, Reference, Run, Verdict, frac
from evals.analysis.experiment_3_posthoc import percent, share_tenths, thinking_estimated
from evals.generators import Split
from evals.graders import CaseGrade, Ratio
from evals.records import CONFIG_FILENAME, EvalRecord, RunSummary, read_records, run_filename
from evals.seeds import Seed, load_seeds

EXPERIMENT: Final = "4"
PROMPT_VERSION: Final = "v4"
PROMPT_SHA256: Final = "9d1fef44a741647a609ae5677950ef8b79e3dde5c9f726f541a39063e76ac064"
DATASET_SHA256: Final = "8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a"
THINKING: Final = "adaptive"
MIN_VALID: Final = 22  # a seed with fewer valid outputs is not evaluable in that configuration
CONTROL_TOLERANCE: Final = 6  # outputs: a larger difference from Experiment 3 is reported
THOUGHT_FIRST_MIN_TOKENS: Final = 50  # "thought first": at least this many thinking tokens
SCENARIO_CALLS_PER_MONTH: Final = 6_000  # 200 model calls a day (hypothetical scenario)

# H4.1, in percent and percentage points.
H41_MIN_SHARE: Final = 60
H41_MIN_LEAD: Final = 20
H41_REFUTING_LEAD: Final = 10


@dataclass(frozen=True)
class Configuration:
    name: str
    model: str
    effort: str
    role: str  # what the section's table says it is for


CONFIGURATIONS: Final = (
    Configuration("A", "claude-haiku-5-5", "low", "control"),
    Configuration("B", "claude-haiku-5-5", "medium", "effort (B against A)"),
    Configuration("C", "claude-sonnet-5-6", "medium", "model (C against B)"),
)
NAMES: Final = tuple(c.name for c in CONFIGURATIONS)
CONTROL: Final = "A"

# What the section holds constant across the three. A run that differs on any is refused.
HELD_CONSTANT: Final[Mapping[str, object]] = MappingProxyType(
    {
        "prompt_version": PROMPT_VERSION,
        "prompt_sha256": PROMPT_SHA256,
        "max_tokens": 4096,
        "runs": 3,
        "split": Split.DEV,
        "variant_count": 120,
        "dataset_sha256": DATASET_SHA256,
    }
)


# --- Reference values (Experiment 3's `v4` run) -------------------------------------------

# The "Reference" column of the selection bars, which also holds every reference H4.2 and
# H4.3 quote.
REFERENCE: Final[Mapping[str, Reference]] = MappingProxyType(
    {
        "S06.misdirection": Reference(0, 24),
        "S06.other_omitted": Reference(0, 24),
        "S05.layering": Reference(18, 24),
        "S10.layering": Reference(20, 23),
        "S02-T.false_positives": Reference(0, 24),
        "S05-T.false_positives": Reference(6, 24),
        "S09.structuring": Reference(11, 23),
        **{f"{s}.required_missing": Reference(0) for s in e3.REQUIRED_SEEDS},
        "S04.risk_not_high": Reference(11, 24),
        "S08.risk_inflation": Reference(0, 24),
        "S03-T.false_positives": Reference(6, 24),
        "all.invalid_outputs": Reference(2, 360),
    }
)
# The values the declared notes quote (out of scope: reported, never a selection bar).
NOTE_REFERENCE: Final[Mapping[str, Reference]] = MappingProxyType(
    {
        "S03.risk_high": Reference(13, 24),
        "S06.risk_high": Reference(12, 24),
    }
)
# "The estimate from text length was `134/358` for `v4`": not an exact reference for H4.1.
THINKING_ESTIMATE_KEY: Final = "all.thinking_estimated"
THINKING_ESTIMATE_REFERENCE: Final = Reference(134, 358)


def _valid_records(run: Run) -> list[EvalRecord]:
    return [r for r in run.records if r.assessment.validation_status is ValidationStatus.VALID]


def reference_counts(run: Run) -> dict[str, Ratio]:
    """Every value the section quotes from Experiment 3's ``v4`` run, counted from ``run``."""
    counts = e3.measure(run.grades)
    valid = _valid_records(run)
    estimated = sum(1 for r in valid if thinking_estimated(r))
    return {
        **{key: counts[key] for key in (*REFERENCE, *NOTE_REFERENCE)},
        THINKING_ESTIMATE_KEY: Ratio(estimated, len(valid)),
    }


# --- Bars ---------------------------------------------------------------------------------


def _at_most(limit: int) -> Callable[[Ratio], bool]:
    return lambda r: r.k <= limit


def _at_least(limit: int) -> Callable[[Ratio], bool]:
    return lambda r: r.k >= limit


# "They are Experiment 3's supporting bars, unchanged."
SELECTION_BARS: Final[tuple[Bar, ...]] = tuple(b for h in e3.HYPOTHESES for b in h.support)


@dataclass(frozen=True)
class Hypothesis:
    name: str
    title: str
    configuration: str  # the configuration whose outputs its bars are about
    support: tuple[Bar, ...]  # supported only if every one is met
    refute: tuple[Bar, ...] = ()  # refuted if any is met
    a_missed_bar_refutes: bool = False  # H4.4: "Refuted if it misses any"


# H4.1 is not here: it is a share of thinking tokens, not a count of graded outputs.
HYPOTHESES: Final[tuple[Hypothesis, ...]] = (
    Hypothesis(
        "H4.2",
        "thinking first removes the contradictions",
        "B",
        support=(
            Bar("S09.structuring", "at most 3", _at_most(3)),
            Bar("S03-T.false_positives", "at most 2", _at_most(2)),
        ),
        refute=(Bar("S09.structuring", "9 or more", _at_least(9)),),
    ),
    Hypothesis(
        "H4.3",
        "effort restores `S04`'s risk",
        "B",
        support=(Bar("S04.risk_not_high", "at most 2", _at_most(2)),),
        refute=(Bar("S04.risk_not_high", "8 or more", _at_least(8)),),
    ),
    Hypothesis(
        "H4.4",
        "Sonnet meets every bar",
        "C",
        support=SELECTION_BARS,
        a_missed_bar_refutes=True,
    ),
)
H41_NAME: Final = "H4.1"
H41_TITLE: Final = "effort makes the model think first"


def _seed(bar: Bar) -> str | None:
    return e3.MEASURE[bar.measure].seed_id


def judged(bar: Bar, valid: Mapping[str, Ratio]) -> bool:
    """A bar is judged in a configuration only when its seed is evaluable there."""
    seed = _seed(bar)
    return seed is None or valid[seed].k >= MIN_VALID


def not_evaluable(valid: Mapping[str, Ratio]) -> tuple[str, ...]:
    """The seeds with fewer than ``MIN_VALID`` valid outputs, in seed order."""
    return tuple(s for s in sorted(valid) if valid[s].k < MIN_VALID)


def _short(seeds: Sequence[str], valid: Mapping[str, Ratio]) -> str:
    return ", ".join(f"`{s}` has {valid[s].k} valid outputs, fewer than {MIN_VALID}" for s in seeds)


def verdict(
    h: Hypothesis, counts: Mapping[str, Ratio], valid: Mapping[str, Ratio]
) -> tuple[Verdict, str]:
    """The section's counting rule over the bars that are judged in the configuration."""
    named = (s for b in (*h.support, *h.refute) if (s := _seed(b)) is not None)
    short = [s for s in dict.fromkeys(named) if valid[s].k < MIN_VALID]
    refuting = [b for b in h.refute if judged(b, valid) and b.met(counts[b.measure])]
    if refuting:
        return Verdict.REFUTED, "refutation bar met: " + e3._describe(refuting, counts)
    missed = [b for b in h.support if judged(b, valid) and not b.met(counts[b.measure])]
    if missed and h.a_missed_bar_refutes:
        return Verdict.REFUTED, "bar missed: " + e3._describe(missed, counts)
    if not missed and not short:
        return Verdict.SUPPORTED, "every bar met"
    why = []
    if missed:
        why.append("no refutation bar met; bar missed: " + e3._describe(missed, counts))
    if short:
        why.append(f"not evaluable in {h.configuration}: {_short(short, valid)}")
    return Verdict.INCONCLUSIVE, "; ".join(why)


# --- Thinking tokens (H4.1) ---------------------------------------------------------------


@dataclass(frozen=True)
class Thinking:
    """The thinking tokens the API reported for one configuration's valid outputs."""

    valid: int
    tokens: tuple[int, ...]  # every reported count, ascending; shorter than valid if any missing
    with_block: int | None  # valid outputs with a thinking block; None if a record has no count

    @property
    def reported(self) -> int:
        return len(self.tokens)

    @property
    def thought_first(self) -> int:
        return sum(1 for t in self.tokens if t >= THOUGHT_FIRST_MIN_TOKENS)

    @property
    def evaluable(self) -> bool:
        """The API reported the count for every valid output, and there is at least one."""
        return self.valid > 0 and self.reported == self.valid

    @property
    def share(self) -> Ratio:
        return Ratio(self.thought_first, self.valid)


def thinking(run: Run) -> Thinking:
    valid = _valid_records(run)
    tokens = sorted(
        r.assessment.thinking_tokens for r in valid if r.assessment.thinking_tokens is not None
    )
    blocks = [r.assessment.thinking_block_count for r in valid]
    with_block = None if None in blocks else sum(1 for b in blocks if b)
    return Thinking(len(valid), tuple(tokens), with_block)


def lead(a: Ratio, b: Ratio) -> Fraction:
    """How far B's share is above A's, in percentage points, exactly."""
    return Fraction(100 * (b.k * a.n - a.k * b.n), a.n * b.n)


def _points(value: Fraction) -> str:
    """Percentage points to one decimal, rounded half away from zero, with a sign."""
    tenths = (abs(value) * 20 + 1) // 2
    sign = "-" if value < 0 else "+"
    return f"{sign}{tenths // 10}.{tenths % 10}"


def _share(r: Ratio) -> str:
    return f"{percent(share_tenths(r.k, r.n))} ({frac(r)})"


def h41(a: Thinking, b: Thinking) -> tuple[Verdict, str]:
    """H4.1 from the exact counts: B's share of thought-first outputs, and its lead over A."""
    missing = [
        f"{name}: the API reported no thinking token count for {t.valid - t.reported} "
        f"of {t.valid} valid outputs"
        for name, t in (("A", a), ("B", b))
        if not t.evaluable
    ]
    if missing:
        return Verdict.NOT_EVALUABLE, "; ".join(missing)
    ahead = lead(a.share, b.share)
    measured = f"B {_share(b.share)}, A {_share(a.share)}, B {_points(ahead)} points against A"
    if ahead < H41_REFUTING_LEAD:
        return Verdict.REFUTED, f"B is less than {H41_REFUTING_LEAD} points above A: {measured}"
    share_met = 100 * b.share.k >= H41_MIN_SHARE * b.share.n
    if share_met and ahead >= H41_MIN_LEAD:
        return Verdict.SUPPORTED, f"every bar met: {measured}"
    missed = []
    if not share_met:
        missed.append(f"B is below {H41_MIN_SHARE}%")
    if ahead < H41_MIN_LEAD:
        missed.append(f"B is less than {H41_MIN_LEAD} points above A")
    return Verdict.INCONCLUSIVE, f"no refutation bar met; {' and '.join(missed)}: {measured}"


# --- Selection ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Candidate:
    """One configuration against the selection bars and the selection rule."""

    configuration: Configuration
    short: tuple[str, ...]  # seeds that are not evaluable in it
    missed: tuple[Bar, ...]  # selection bars it misses on evaluable seeds
    cost: graders.CostSummary

    @property
    def eligible(self) -> bool:
        return not self.short and not self.missed

    @property
    def mean_cost(self) -> Fraction:
        """Mean cost per assessment in micro-USD, exactly."""
        return Fraction(self.cost.total_micro_usd, self.cost.assessments)


def candidate(
    configuration: Configuration,
    counts: Mapping[str, Ratio],
    valid: Mapping[str, Ratio],
    cost: graders.CostSummary,
) -> Candidate:
    missed = tuple(b for b in SELECTION_BARS if judged(b, valid) and not b.met(counts[b.measure]))
    return Candidate(configuration, not_evaluable(valid), missed, cost)


def select(candidates: Sequence[Candidate]) -> Candidate | None:
    """The cheapest configuration that meets every selection bar, or None."""
    eligible = [c for c in candidates if c.eligible]
    if not eligible:
        return None
    return min(eligible, key=lambda c: c.mean_cost)  # min keeps the earliest on a tie


# The section's selection rule, last item.
SELECTION_SCOPE: Final = (
    "Selection only decides which configuration `v5` builds on. It does not change the "
    "production default, which waits for a final configuration confirmed on `holdout`."
)


def selection_summary(candidates: Sequence[Candidate]) -> str:
    chosen = select(candidates)
    if chosen is None:
        return (
            "No selection: no configuration meets every selection bar with every seed "
            "evaluable. The misses are reported as measured."
        )
    eligible = [c.configuration.name for c in candidates if c.eligible]
    tied = [
        c.configuration.name
        for c in candidates
        if c.eligible and c is not chosen and c.mean_cost == chosen.mean_cost
    ]
    out = (
        f"Selected: {chosen.configuration.name} (`{chosen.configuration.model}`, effort "
        f"`{chosen.configuration.effort}`), the cheapest by mean cost per assessment of the "
        f"configurations that meet every selection bar ({', '.join(eligible)})."
    )
    if tied:
        out += f" Same mean cost as {', '.join(tied)}: the earlier configuration is taken."
    return out


# --- Control check ------------------------------------------------------------------------


def control_check(counts: Mapping[str, Ratio], valid: Mapping[str, Ratio]) -> list[ControlRow]:
    """A against every value the section quotes from Experiment 3's ``v4`` run."""
    rows = []
    for key, reference in {**REFERENCE, **NOTE_REFERENCE}.items():
        seed_id = e3.MEASURE[key].seed_id
        evaluable = seed_id is None or valid[seed_id].k >= MIN_VALID
        rows.append(ControlRow(key, reference, counts[key], evaluable))
    return rows


# --- Cost on alerted variants -------------------------------------------------------------


@dataclass(frozen=True)
class AlertedCost:
    records: int  # records where a rule fired
    total_micro_usd: int

    @property
    def projected_micro_usd(self) -> int | None:
        """Mean cost on alerted variants times the scenario's calls a month, rounded half up."""
        if not self.records:
            return None
        return (2 * self.total_micro_usd * SCENARIO_CALLS_PER_MONTH + self.records) // (
            2 * self.records
        )


def alerted_cost(run: Run) -> AlertedCost:
    alerted = [r.assessment.cost_micro_usd for r in run.records if r.assessment.alert_ids]
    return AlertedCost(len(alerted), sum(alerted))


def _usd(micro_usd: int) -> str:
    cents = (micro_usd + 5_000) // 10_000
    return f"{cents // 100}.{cents % 100:02d} USD"


# --- Runs ---------------------------------------------------------------------------------


def load_run(
    run_dir: Path, configuration: Configuration, seeds: Mapping[str, Seed] | None = None
) -> Run:
    """A run directory made as ``configuration`` under the section's held-constant settings."""
    seeds = seeds if seeds is not None else {s.seed_id: s for s in load_seeds()}
    summary = RunSummary.model_validate_json((run_dir / CONFIG_FILENAME).read_bytes())
    config = summary.config
    for field, expected in HELD_CONSTANT.items():
        if getattr(config, field) != expected:
            raise ValueError(
                f"{run_dir.name}: {field} is {getattr(config, field)}, "
                f"Experiment 4 holds it at {expected}"
            )
    for field in ("model", "effort"):
        if getattr(config, field) != getattr(configuration, field):
            raise ValueError(
                f"{run_dir.name}: {field} is {getattr(config, field)}, configuration "
                f"{configuration.name} uses {getattr(configuration, field)}"
            )
    paths = [run_dir / run_filename(r) for r in range(1, config.runs + 1)]
    records = tuple(read_records(p for p in paths if p.exists()))
    for record in records:
        a = record.assessment
        where = f"{run_dir.name}: {record.variant_id} run {record.run}"
        if (a.prompt_version, a.prompt_sha256) != (config.prompt_version, config.prompt_sha256):
            raise ValueError(f"{where} was not made with the run's prompt")
        if record.split is not Split.DEV:
            raise ValueError(f"{run_dir.name}: {record.variant_id} is not a dev variant")
        sent = (
            a.requested_model,
            a.request_parameters.effort,
            a.request_parameters.max_tokens,
            a.request_parameters.thinking.type,
        )
        expected_sent = (configuration.model, configuration.effort, config.max_tokens, THINKING)
        if sent != expected_sent:
            raise ValueError(
                f"{where} was not sent with configuration {configuration.name}'s settings"
            )
    return Run(run_dir, summary, records, tuple(graders.grade_all(records, seeds)))


@dataclass(frozen=True)
class Analysis:
    """The three runs, keyed by configuration name in the order A, B, C."""

    runs: Mapping[str, Run]
    seeds: Mapping[str, Seed]
    counts: Mapping[str, Mapping[str, Ratio]]
    valid: Mapping[str, Mapping[str, Ratio]]
    thinking: Mapping[str, Thinking]

    def candidates(self) -> list[Candidate]:
        return [
            candidate(
                c,
                self.counts[c.name],
                self.valid[c.name],
                graders.cost_summary(self.runs[c.name].grades),
            )
            for c in CONFIGURATIONS
        ]

    def verdicts(self) -> list[tuple[str, str, Verdict, str]]:
        """(name, title, verdict, why) for H4.1 to H4.4."""
        first, why = h41(self.thinking["A"], self.thinking["B"])
        out = [(H41_NAME, H41_TITLE, first, why)]
        for h in HYPOTHESES:
            result, reason = verdict(h, self.counts[h.configuration], self.valid[h.configuration])
            out.append((h.name, h.title, result, reason))
        return out


def analyse(a_dir: Path, b_dir: Path, c_dir: Path) -> Analysis:
    seeds = {s.seed_id: s for s in load_seeds()}
    seed_ids = sorted(seeds)
    runs = {
        c.name: load_run(directory, c, seeds)
        for c, directory in zip(CONFIGURATIONS, (a_dir, b_dir, c_dir), strict=True)
    }
    return Analysis(
        runs=runs,
        seeds=seeds,
        counts={name: e3.measure(run.grades) for name, run in runs.items()},
        valid={name: e3.valid_per_seed(run.grades, seed_ids) for name, run in runs.items()},
        thinking={name: thinking(run) for name, run in runs.items()},
    )


# --- Output -------------------------------------------------------------------------------

REFERENCE_HEADER: Final = "Experiment 3 `v4`"


def _header(name: str) -> str:
    return f"{name} (control)" if name == CONTROL else name


def _per_run(a: Analysis, value: Callable[[Run], str]) -> list[str]:
    return [value(a.runs[name]) for name in NAMES]


def _served(run: Run) -> str:
    served = sorted({r.assessment.model for r in run.records if r.assessment.model is not None})
    return ", ".join(f"`{m}`" for m in served) or "none recorded"


def runs_table(a: Analysis) -> str:
    def row(name: str, value: Callable[[Run], str]) -> list[str]:
        return [name, *_per_run(a, value)]

    return e3._table(
        ["", *(_header(name) for name in NAMES)],
        [
            row("Run directory", lambda r: f"`{r.directory.name}`"),
            row("Model requested", lambda r: f"`{r.summary.config.model}`"),
            row("Model served", _served),
            row("Effort", lambda r: f"`{r.summary.config.effort}`"),
            row("Prompt SHA-256", lambda r: f"`{r.summary.config.prompt_sha256}`"),
            row("Hypotheses cited", e3._hypotheses),
            row("Installed versions", e3._dependencies),
            row(
                "Calls completed",
                lambda r: (
                    f"{r.summary.outcome.completed_calls} of {r.summary.config.planned_calls}"
                ),
            ),
            row("Stopped early", lambda r: r.summary.outcome.stopped_early or "no"),
            row("First to last call (UTC)", e3._calls),
            row("Validation statuses", e3._statuses),
            row("Cost (micro-USD)", e3._cost),
        ],
    )


def run_notes(a: Analysis) -> list[str]:
    """Anything about the three runs that the section's design does not expect."""
    notes = []
    for name in NAMES:
        run = a.runs[name]
        config, outcome = run.summary.config, run.summary.outcome
        if len(run.records) != config.planned_calls:
            notes.append(f"{name} has {len(run.records)} records of {config.planned_calls}.")
        if outcome.stopped_early is not None:
            notes.append(f"{name} stopped early: {outcome.stopped_early}.")
        if config.hypotheses.experiment != EXPERIMENT:
            notes.append(f"{name} does not cite experiment {EXPERIMENT}.")
        if config.dependencies is None:
            notes.append(f"{name} did not record its installed versions.")
    configs = [a.runs[name].summary.config for name in NAMES]
    if len({c.dependencies for c in configs}) != 1:
        notes.append("The three runs did not record the same installed versions.")
    if len({c.hypotheses.commit for c in configs}) != 1:
        notes.append("The three runs do not cite the same hypotheses commit.")
    return notes


def valid_table(a: Analysis) -> str:
    def cell(r: Ratio) -> str:
        return frac(r) if r.k >= MIN_VALID else f"{frac(r)} (not evaluable)"

    return e3._table(
        ["seed", *(f"{_header(name)} valid" for name in NAMES)],
        [[f"`{s}`", *(cell(a.valid[name][s]) for name in NAMES)] for s in sorted(a.seeds)],
    )


def control_table(rows: Sequence[ControlRow]) -> str:
    def difference(row: ControlRow) -> list[str]:
        if not row.evaluable:
            return ["not evaluable", "not evaluable"]
        return [f"{row.difference:+d}", e3._yes(row.flagged)]

    return e3._table(
        [
            "reference value",
            REFERENCE_HEADER,
            CONTROL,
            "difference",
            f"more than {CONTROL_TOLERANCE}",
        ],
        [
            [e3.MEASURE[r.key].label, str(r.reference), frac(r.measured), *difference(r)]
            for r in rows
        ],
    )


def control_summary(rows: Sequence[ControlRow]) -> str:
    flagged = [e3.MEASURE[r.key].label for r in rows if r.flagged]
    unknown = [e3.MEASURE[r.key].label for r in rows if not r.evaluable]
    out = (
        f"Control check: {len(flagged)} reference value(s) differ by more than "
        f"{CONTROL_TOLERANCE} outputs: {', '.join(flagged)}."
        if flagged
        else f"Control check: no reference value differs by more than {CONTROL_TOLERANCE} outputs."
    )
    if unknown:
        out += f" Not evaluable in {CONTROL}: {', '.join(unknown)}."
    return out


def _tokens(t: Thinking) -> str:
    if not t.tokens:
        return "none reported"
    return f"{t.tokens[0]} / {statistics.median(t.tokens):g} / {t.tokens[-1]}"


def thinking_table(a: Analysis) -> str:
    def row(name: str) -> list[str]:
        t = a.thinking[name]
        return [
            _header(name),
            str(t.valid),
            f"{t.reported}/{t.valid}",
            f"{t.thought_first}/{t.valid}" if t.evaluable else "not evaluable",
            percent(share_tenths(t.thought_first, t.valid)) if t.evaluable else "not evaluable",
            "not recorded" if t.with_block is None else f"{t.with_block}/{t.valid}",
            _tokens(t),
        ]

    return e3._table(
        [
            "configuration",
            "valid outputs",
            "count reported by the API",
            f"thought first (at least {THOUGHT_FIRST_MIN_TOKENS} thinking tokens)",
            "share",
            "with a thinking block",
            "thinking tokens (min / median / max)",
        ],
        [row(name) for name in NAMES],
    )


def thinking_summary(a: Analysis) -> str:
    result, why = h41(a.thinking["A"], a.thinking["B"])
    return f"{H41_NAME}: {result.value}. {why[0].upper()}{why[1:]}."


def _met(bar: Bar, counts: Mapping[str, Ratio], valid: Mapping[str, Ratio]) -> str:
    if not judged(bar, valid):
        return "not evaluable"
    return e3._yes(bar.met(counts[bar.measure]))


def bars_table(a: Analysis) -> str:
    """H4.2 and H4.3: every bar, with the three configurations and B's result."""
    rows = []
    for h in HYPOTHESES:
        if h.support is SELECTION_BARS:
            continue  # H4.4's bars are the selection bars, in their own table
        for kind, bars in (("supported if", h.support), ("refuted if", h.refute)):
            for b in bars:
                rows.append(
                    [
                        h.name,
                        e3.MEASURE[b.measure].label,
                        f"{kind} {b.text}",
                        str(REFERENCE[b.measure]),
                        *(frac(a.counts[name][b.measure]) for name in NAMES),
                        _met(b, a.counts[h.configuration], a.valid[h.configuration]),
                    ]
                )
    return e3._table(["hypothesis", "value", "bar", REFERENCE_HEADER, *NAMES, "bar met by B"], rows)


def selection_bars_table(a: Analysis) -> str:
    words = {"yes": "met", "no": "missed"}

    def cell(name: str, bar: Bar) -> str:
        result = _met(bar, a.counts[name], a.valid[name])
        return f"{frac(a.counts[name][bar.measure])}, {words.get(result, result)}"

    return e3._table(
        ["value", "bar", REFERENCE_HEADER, *(_header(name) for name in NAMES)],
        [
            [
                e3.MEASURE[b.measure].label,
                b.text,
                str(REFERENCE[b.measure]),
                *(cell(name, b) for name in NAMES),
            ]
            for b in SELECTION_BARS
        ],
    )


def verdicts_table(a: Analysis) -> str:
    return e3._table(
        ["hypothesis", "verdict", "why"],
        [[f"{name} ({title})", result.value, why] for name, title, result, why in a.verdicts()],
    )


def selection_table(candidates: Sequence[Candidate]) -> str:
    def row(c: Candidate) -> list[str]:
        mean = f"{c.cost.mean_micro_usd:.1f}" if c.cost.assessments else "no record"
        return [
            _header(c.configuration.name),
            ", ".join(f"`{s}`" for s in c.short) or "none",
            "; ".join(f"{e3.MEASURE[b.measure].label} ({b.text})" for b in c.missed) or "none",
            mean,
            e3._yes(c.eligible),
        ]

    return e3._table(
        [
            "configuration",
            "seeds not evaluable",
            "selection bars missed",
            "mean cost per assessment (micro-USD)",
            "can be selected",
        ],
        [row(c) for c in candidates],
    )


def notes_table(a: Analysis) -> str:
    return e3._table(
        ["value", REFERENCE_HEADER, *(_header(name) for name in NAMES)],
        [
            [e3.MEASURE[key].label, str(ref), *(frac(a.counts[name][key]) for name in NAMES)]
            for key, ref in NOTE_REFERENCE.items()
        ],
    )


def alerted_cost_table(a: Analysis) -> str:
    def row(name: str) -> list[str]:
        cost = alerted_cost(a.runs[name])
        projected = cost.projected_micro_usd
        if projected is None:
            return [_header(name), "0", "no record", "no record"]
        return [
            _header(name),
            str(cost.records),
            f"{cost.total_micro_usd / cost.records:.1f}",
            f"{projected:,} micro-USD ({_usd(projected)})",
        ]

    return e3._table(
        [
            "configuration",
            "records on alerted variants",
            "mean cost per assessment (micro-USD)",
            f"projected to {SCENARIO_CALLS_PER_MONTH:,} calls a month",
        ],
        [row(name) for name in NAMES],
    )


def _by_seed(a: Analysis) -> dict[str, dict[str, list[CaseGrade]]]:
    return {name: graders.by_seed(a.runs[name].grades) for name in NAMES}


def false_positive_table(a: Analysis) -> str:
    """Every negative control: valid outputs that raise risk or name any typology."""
    grouped = _by_seed(a)

    def cell(grades: Sequence[CaseGrade]) -> str:
        valid = [g for g in grades if g.graded]
        return f"{e3._false_positives(valid)}/{len(valid)}"

    controls = [s for s in sorted(a.seeds) if a.seeds[s].is_negative_control]
    return e3._table(
        ["negative control", *(_header(name) for name in NAMES)],
        [[f"`{s}`", *(cell(grouped[name].get(s, [])) for name in NAMES)] for s in controls],
    )


def answers_table(a: Analysis) -> str:
    """Per seed: every answer of each configuration, typologies in the vocabulary's order."""
    grouped = _by_seed(a)
    return e3._table(
        ["seed", *(f"{_header(name)} answers" for name in NAMES)],
        [
            [f"`{s}`", *(e3._answers(grouped[name].get(s, [])) for name in NAMES)]
            for s in sorted(a.seeds)
        ],
    )


def not_valid_table(a: Analysis) -> str:
    """Every record of the three runs that is not ``valid``, with what the record says."""
    rows = []
    for name in NAMES:
        for record in sorted(a.runs[name].records, key=lambda r: (r.variant_id, r.run)):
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
                    name,
                    f"`{record.variant_id}`",
                    str(record.run),
                    f"`{m.validation_status.value}`",
                    "none" if m.stop_reason is None else f"`{m.stop_reason}`",
                    "; ".join(detail) or "none",
                ]
            )
    if not rows:
        return "Every output of the three runs is valid."
    return e3._table(["configuration", "variant", "run", "status", "stop reason", "detail"], rows)


def configurations_table() -> str:
    return e3._table(
        ["configuration", "model", "effort", "isolates"],
        [
            [_header(c.name), f"`{c.model}`", f"`{c.effort}`", "" if c.name == CONTROL else c.role]
            for c in CONFIGURATIONS
        ],
    )


def render(a: Analysis) -> str:
    rows = control_check(a.counts[CONTROL], a.valid[CONTROL])
    notes = run_notes(a)
    candidates = a.candidates()
    out = [
        f"# Experiment 4: effort and model for prompt `{PROMPT_VERSION}`",
        "",
        "## Configurations",
        "",
        configurations_table(),
        "",
        "## Runs",
        "",
        runs_table(a),
        "",
        "All three runs: "
        + ", ".join(f"{k} {v}" for k, v in HELD_CONSTANT.items())
        + f", thinking {THINKING}.",
        *(["", *(f"Note: {n}" for n in notes)] if notes else []),
        "",
        f"## Valid outputs per seed (fewer than {MIN_VALID} is not evaluable)",
        "",
        valid_table(a),
        "",
        f"## Control check ({CONTROL} against Experiment 3's `{PROMPT_VERSION}` run)",
        "",
        control_table(rows),
        "",
        control_summary(rows),
        "",
        "## Thinking tokens reported by the API (valid outputs)",
        "",
        thinking_table(a),
        "",
        thinking_summary(a),
        "",
        "## Bars of H4.2 and H4.3 (counts over valid outputs; bars are for B)",
        "",
        bars_table(a),
        "",
        "## Selection bars (counts over valid outputs)",
        "",
        selection_bars_table(a),
        "",
        "## Verdicts",
        "",
        verdicts_table(a),
        "",
        "## Selection",
        "",
        selection_table(candidates),
        "",
        selection_summary(candidates),
        "",
        SELECTION_SCOPE,
        "",
        "## Declared notes (reported, not selection bars)",
        "",
        notes_table(a),
        "",
        alerted_cost_table(a),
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
        description=(
            "Experiment 4: hypotheses, selection bars, control check and selection from the "
            "three run directories."
        )
    )
    for c in CONFIGURATIONS:
        parser.add_argument(
            f"{c.name.lower()}_dir",
            type=Path,
            help=f"the run directory of configuration {c.name} ({c.model}, effort {c.effort})",
        )
    args = parser.parse_args(argv)
    try:
        analysis = analyse(args.a_dir, args.b_dir, args.c_dir)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(render(analysis), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
