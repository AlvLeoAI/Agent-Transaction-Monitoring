"""Experiment 3, post hoc: observations that were not pre-registered.

Offline, no API calls. Rebuilds the eval dataset from the committed generators, checks its
hash against the one Experiment 3's runs record, and reads the committed JSONL of the two
runs (``v2`` control, ``v4`` under test). Prints the tables and figures quoted under
"Post-hoc observations (not pre-registered)" in ``docs/eval/experiment-hypotheses.md``
(Experiment 3, Results)::

    uv run python -m evals.analysis.experiment_3_posthoc

Nothing here is a hypothesis or changes a verdict: every question was chosen after the
results were seen. Counts are over valid outputs only, as in the section's counting rule.

Three things are not measurements of the code graders:

- The share a rationale states is found by a plain pattern match (``STATED_SHARE``), not by
  a grader. It is compared with the share the variant's payments have.
- "Thinking" is an estimate. A record stores the output token count and the text block
  (``raw_output``), not the thinking, so an output with fewer than
  ``THINKING_CHARS_PER_TOKEN`` characters of text per output token is taken to have spent
  tokens on thinking. The model decides when to think (``thinking`` is ``adaptive``), so
  the two groups hold different variants: the split is confounded with the variant.
- The ``S04`` breakdown has 4 variants per memo, and the memo is confounded with the amount.
"""

import re
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Final

from agent_transaction_monitoring.assessment import RiskLevel, Typology
from evals import graders
from evals.analysis import experiment_3 as e3
from evals.generators import Split, Variant, build_dataset, dataset_sha256
from evals.graders import CaseGrade, Ratio
from evals.records import EvalRecord

RUNS_DIR: Final = Path(__file__).resolve().parent.parent / "runs"
CONTROL_RUN: Final = "20261225T163105Z-v2-dev"
TEST_RUN: Final = "20261225T163105Z-v4-dev"
VERSIONS: Final = (e3.CONTROL_VERSION, e3.TEST_VERSION)

# "7 to 10% of the 500 per-transaction limit", "80-100% of the 500 per-transaction limit",
# "6% to 97% of the 500.00 per-transaction limit": a range of shares of that one limit.
STATED_SHARE: Final = re.compile(
    r"(?P<low>\d+(?:\.\d)?)\s*(?:%|percent)?\s*(?:-|to)\s*(?P<high>\d+(?:\.\d)?)\s*(?:%|percent)"
    r"\s+of\s+the\s+[\d.,]+\s+per-transaction\s+limit"
)
SHARE_TOLERANCE_TENTHS: Final = 10  # one percentage point, at either end of the range
# ``system_v4.md``: structuring is payments "each close to the per-transaction limit (80% of
# it or more)".
STRUCTURING_SHARE_TENTHS: Final = 800
THINKING_CHARS_PER_TOKEN: Final = 2
HIGH_LABELLED_SEEDS: Final = ("S03", "S04", "S06")


@dataclass(frozen=True)
class PostHoc:
    analysis: e3.Analysis
    variants: Mapping[str, Variant]  # dev variants, by id

    def run(self, version: str) -> e3.Run:
        return self.analysis.control if version == e3.CONTROL_VERSION else self.analysis.test


def analyse(runs_dir: Path = RUNS_DIR) -> PostHoc:
    """Experiment 3's two committed runs and the dev variants they were asked about."""
    analysis = e3.analyse(runs_dir / CONTROL_RUN, runs_dir / TEST_RUN)
    # The hash covers the whole dataset, as the runner computes it; only dev rows are read.
    dataset = build_dataset(analysis.seeds.values())
    if dataset_sha256(dataset) != e3.DATASET_SHA256:
        raise ValueError("the committed generators give another dataset than the runs record")
    variants = {v.variant_id: v for v in dataset if v.split is Split.DEV}
    return PostHoc(analysis=analysis, variants=variants)


def _valid(grades: Sequence[CaseGrade], seed_id: str | None = None) -> list[CaseGrade]:
    return sorted(
        (g for g in grades if g.graded and seed_id in (None, g.seed_id)),
        key=lambda g: (g.variant_id, g.run),
    )


def _records(run: e3.Run) -> dict[tuple[str, int], EvalRecord]:
    return {(r.variant_id, r.run): r for r in run.records}


def _names(g: CaseGrade, typology: Typology) -> bool:
    return typology in (g.predicted_typologies or ())


# --- Shares of a limit, without floats ------------------------------------------------------


def share_tenths(amount: int, limit: int) -> int:
    """``amount / limit`` in tenths of a percent, rounded half up."""
    return (amount * 2000 + limit) // (2 * limit)


def percent(tenths: int) -> str:
    return f"{tenths // 10}.{tenths % 10}%"


def _per_tx_limit(variant: Variant) -> int:
    (mandate,) = variant.mandates
    return mandate.max_amount_per_transaction


def _share_range(variant: Variant) -> tuple[int, int]:
    """Lowest and highest payment of the variant, as shares of its per-transaction limit."""
    limit = _per_tx_limit(variant)
    shares = [share_tenths(p.amount, limit) for p in variant.all_payments()]
    return min(shares), max(shares)


def _range_text(shares: tuple[int, int]) -> str:
    return f"{percent(shares[0])} to {percent(shares[1])}"


# --- `S09` under `v4`: the share the rationale states ---------------------------------------


class ShareClaim(StrEnum):
    AS_IT_IS = "yes"
    ANOTHER = "no"
    NONE = "no share stated"


def _tenths(text: str) -> int:
    whole, _, tenth = text.partition(".")
    return int(whole) * 10 + int(tenth or 0)


def stated_share(rationale: str) -> tuple[int, int] | None:
    """The first range of shares of the per-transaction limit that the rationale states."""
    match = STATED_SHARE.search(rationale)
    if match is None:
        return None
    return _tenths(match["low"]), _tenths(match["high"])


@dataclass(frozen=True)
class StatedShare:
    variant_id: str
    run: int
    payments: int
    actual: tuple[int, int]  # tenths of a percent: lowest and highest payment
    stated: tuple[int, int] | None  # tenths of a percent, as the rationale gives them

    @property
    def claim(self) -> ShareClaim:
        if self.stated is None:
            return ShareClaim.NONE
        close = all(
            abs(s - a) <= SHARE_TOLERANCE_TENTHS
            for s, a in zip(self.stated, self.actual, strict=True)
        )
        return ShareClaim.AS_IT_IS if close else ShareClaim.ANOTHER


def s09_stated_shares(p: PostHoc) -> list[StatedShare]:
    """Every valid ``v4`` ``S09`` output that names ``structuring``."""
    run = p.run(e3.TEST_VERSION)
    records = _records(run)
    rows = []
    for g in _valid(run.grades, "S09"):
        if not _names(g, Typology.STRUCTURING):
            continue
        output = records[(g.variant_id, g.run)].assessment.assessment
        if output is None:
            raise ValueError(f"{g.variant_id} run {g.run}: a valid grade without an assessment")
        variant = p.variants[g.variant_id]
        rows.append(
            StatedShare(
                variant_id=g.variant_id,
                run=g.run,
                payments=len(variant.all_payments()),
                actual=_share_range(variant),
                stated=stated_share(output.rationale),
            )
        )
    return rows


def s09_table(rows: Sequence[StatedShare]) -> str:
    return e3._table(
        [
            "variant",
            "run",
            "payments",
            "share of the per-tx limit, lowest to highest payment",
            "share the rationale states",
            "states the share the payments have",
        ],
        [
            [
                f"`{r.variant_id}`",
                str(r.run),
                str(r.payments),
                _range_text(r.actual),
                _range_text(r.stated) if r.stated is not None else "none",
                r.claim.value,
            ]
            for r in rows
        ],
    )


def s09_summary(rows: Sequence[StatedShare]) -> str:
    claims = Counter(r.claim for r in rows)
    highest = max(r.actual[1] for r in rows)
    text = (
        f"Of the {len(rows)} valid `{e3.TEST_VERSION}` outputs on `S09` that name "
        f"`structuring`, {claims[ShareClaim.AS_IT_IS]} state the share the payments have and "
        f"{claims[ShareClaim.ANOTHER]} state another share. No payment of these variants is "
        f"above {percent(highest)} of the per-transaction limit; `{e3.TEST_VERSION}`'s "
        f"definition asks for {percent(STRUCTURING_SHARE_TENTHS)} or more."
    )
    if claims[ShareClaim.NONE]:
        text += f" {claims[ShareClaim.NONE]} state no share of that limit."
    return text


# --- `S03-T` under `v4`: how many payments the false positives are on ------------------------


@dataclass(frozen=True)
class FalsePositive:
    variant_id: str
    run: int
    answer: str
    payments: int


def s03t_false_positives(p: PostHoc) -> list[FalsePositive]:
    """Every valid ``v4`` ``S03-T`` output that raises risk or names a typology."""
    return [
        FalsePositive(
            variant_id=g.variant_id,
            run=g.run,
            answer=e3._answers([g]).removesuffix(" (1)"),
            payments=len(p.variants[g.variant_id].all_payments()),
        )
        for g in _valid(p.run(e3.TEST_VERSION).grades, "S03-T")
        if graders.is_false_positive(g)
    ]


def s03t_table(rows: Sequence[FalsePositive]) -> str:
    return e3._table(
        ["variant", "run", "answer", "payments"],
        [[f"`{r.variant_id}`", str(r.run), r.answer, str(r.payments)] for r in rows],
    )


def s03t_summary(p: PostHoc, rows: Sequence[FalsePositive]) -> str:
    single = sum(r.payments == 1 for r in rows)
    variants = [v for v in p.variants.values() if v.seed_id == "S03-T"]
    alone = sum(len(v.all_payments()) == 1 for v in variants)
    return (
        f"{single} of the {len(rows)} `{e3.TEST_VERSION}` false positives on `S03-T` are on "
        f"a single payment: the variant has no earlier payment. {alone} of the "
        f"{len(variants)} `S03-T` dev variants are a single payment."
    )


# --- Pass rate with and without thinking (estimate) ------------------------------------------


def thinking_estimated(record: EvalRecord) -> bool:
    """Estimate: fewer than ``THINKING_CHARS_PER_TOKEN`` text characters per output token."""
    a = record.assessment
    if a.raw_output is None or a.usage is None:
        raise ValueError(f"{record.variant_id} run {record.run}: no output to estimate from")
    return len(a.raw_output) < THINKING_CHARS_PER_TOKEN * a.usage.output_tokens


def _hundredths(record: EvalRecord) -> int:
    """Text characters per output token, in hundredths, rounded down."""
    a = record.assessment
    if a.raw_output is None or a.usage is None:
        raise ValueError(f"{record.variant_id} run {record.run}: no output to estimate from")
    return len(a.raw_output) * 100 // a.usage.output_tokens


def _thinking_by_case(run: e3.Run) -> dict[tuple[str, int], bool]:
    """Valid outputs only: whether each is estimated to have used thinking."""
    records = _records(run)
    return {
        (g.variant_id, g.run): thinking_estimated(records[(g.variant_id, g.run)])
        for g in _valid(run.grades)
    }


def pass_by_thinking(run: e3.Run) -> dict[str, tuple[Ratio, Ratio]]:
    """Per seed and for ``all``: outputs passing every check, with and without thinking."""
    thinking = _thinking_by_case(run)
    out: dict[str, tuple[Ratio, Ratio]] = {}
    valid = _valid(run.grades)
    for seed_id in [*sorted({g.seed_id for g in valid}), "all"]:
        grades = [g for g in valid if seed_id in ("all", g.seed_id)]
        with_thinking = [g for g in grades if thinking[(g.variant_id, g.run)]]
        without = [g for g in grades if not thinking[(g.variant_id, g.run)]]
        out[seed_id] = (
            Ratio(sum(g.passed for g in with_thinking), len(with_thinking)),
            Ratio(sum(g.passed for g in without), len(without)),
        )
    return out


def _cell(r: Ratio) -> str:
    return e3.frac(r) if r.n else "none"


def thinking_table(p: PostHoc) -> str:
    by_version = {v: pass_by_thinking(p.run(v)) for v in VERSIONS}
    header = ["seed"]
    for v in VERSIONS:
        header += [f"`{v}` passed, thinking (est.)", f"`{v}` passed, no thinking (est.)"]
    rows = []
    for seed_id in [*sorted(p.analysis.seeds), "all"]:
        row = [f"`{seed_id}`" if seed_id != "all" else "all seeds"]
        for v in VERSIONS:
            with_thinking, without = by_version[v].get(seed_id, (Ratio(0, 0), Ratio(0, 0)))
            row += [_cell(with_thinking), _cell(without)]
        rows.append(row)
    return e3._table(header, rows)


def thinking_variants(run: e3.Run) -> tuple[int, int, int]:
    """Variants whose valid outputs are all, none or partly estimated to use thinking."""
    seen: dict[str, set[bool]] = {}
    for (variant_id, _), flag in _thinking_by_case(run).items():
        seen.setdefault(variant_id, set()).add(flag)
    every = sum(flags == {True} for flags in seen.values())
    none = sum(flags == {False} for flags in seen.values())
    return every, none, len(seen) - every - none


def thinking_gap(run: e3.Run) -> tuple[int, int]:
    """Characters per output token, in hundredths: highest below the threshold, lowest above."""
    records = _records(run)
    ratios = [_hundredths(records[(g.variant_id, g.run)]) for g in _valid(run.grades)]
    threshold = THINKING_CHARS_PER_TOKEN * 100
    return max(r for r in ratios if r < threshold), min(r for r in ratios if r >= threshold)


def thinking_notes(p: PostHoc) -> list[str]:
    notes = []
    for v in VERSIONS:
        run = p.run(v)
        every, none, mixed = thinking_variants(run)
        below, above = thinking_gap(run)
        estimated = sum(_thinking_by_case(run).values())
        notes.append(
            f"- `{v}`: {estimated} of {len(_valid(run.grades))} valid outputs are estimated "
            f"to use thinking. By variant: {every} on every valid output, {none} on none, "
            f"{mixed} on some. Characters per output token: the highest value below "
            f"{THINKING_CHARS_PER_TOKEN} is {below // 100}.{below % 100:02d} and the lowest "
            f"value at or above it is {above // 100}.{above % 100:02d}."
        )
    return notes


# --- `S03`, `S04` and `S06` rated `high` ------------------------------------------------------


def high_counts(run: e3.Run) -> dict[str, Ratio]:
    """Per seed labelled ``high`` in ``HIGH_LABELLED_SEEDS`` and for their sum."""
    out = {}
    for seed_id in HIGH_LABELLED_SEEDS:
        grades = _valid(run.grades, seed_id)
        out[seed_id] = Ratio(sum(g.predicted_risk is RiskLevel.HIGH for g in grades), len(grades))
    out["all"] = Ratio(sum(r.k for r in out.values()), sum(r.n for r in out.values()))
    return out


def high_table(p: PostHoc) -> str:
    counts = {v: high_counts(p.run(v)) for v in VERSIONS}
    label = " + ".join(f"`{s}`" for s in HIGH_LABELLED_SEEDS)
    return e3._table(
        ["seed", *(f"`{v}` rated `high`" for v in VERSIONS)],
        [
            [f"`{s}`" if s != "all" else label, *(e3.frac(counts[v][s]) for v in VERSIONS)]
            for s in [*HIGH_LABELLED_SEEDS, "all"]
        ],
    )


# --- `S04` by memo and by amount share --------------------------------------------------------


@dataclass(frozen=True)
class S04Row:
    variant_id: str
    memo_id: str
    share: int  # amount / per-transaction limit, tenths of a percent
    risk_by_version: Mapping[str, tuple[RiskLevel, ...]]  # valid outputs, run 1 first


def s04_rows(p: PostHoc) -> list[S04Row]:
    """One row per ``S04`` dev variant, lowest amount share first."""
    rows = []
    for variant in p.variants.values():
        if variant.seed_id != "S04":
            continue
        if variant.memo_id is None:
            raise ValueError(f"{variant.variant_id}: no memo")
        risk_by_version = {}
        for v in VERSIONS:
            grades = [
                g for g in _valid(p.run(v).grades, "S04") if g.variant_id == variant.variant_id
            ]
            risk_by_version[v] = tuple(g.predicted_risk for g in grades if g.predicted_risk)
        rows.append(
            S04Row(
                variant_id=variant.variant_id,
                memo_id=variant.memo_id,
                share=share_tenths(variant.transaction.amount, _per_tx_limit(variant)),
                risk_by_version=risk_by_version,
            )
        )
    return sorted(rows, key=lambda r: (r.share, r.variant_id))


def _letters(levels: Sequence[RiskLevel]) -> str:
    return "".join(level.value[0].upper() for level in levels)


def _medium(rows: Sequence[S04Row], version: str) -> str:
    answers = [level for row in rows for level in row.risk_by_version[version]]
    return f"{answers.count(RiskLevel.MEDIUM)}/{len(answers)}"


def _span(rows: Sequence[S04Row]) -> str:
    return _range_text((min(r.share for r in rows), max(r.share for r in rows)))


def s04_variant_table(rows: Sequence[S04Row]) -> str:
    """Each letter is one valid run (H high, M medium, L low), run 1 first."""
    return e3._table(
        ["variant", "memo", "amount / per-tx limit", *(f"`{v}`" for v in VERSIONS)],
        [
            [
                f"`{r.variant_id}`",
                f"`{r.memo_id}`",
                percent(r.share),
                *(_letters(r.risk_by_version[v]) for v in VERSIONS),
            ]
            for r in rows
        ],
    )


def s04_memo_table(rows: Sequence[S04Row]) -> str:
    out = []
    for memo_id in sorted({r.memo_id for r in rows}):
        group = [r for r in rows if r.memo_id == memo_id]
        out.append(
            [f"`{memo_id}`", str(len(group)), _span(group), *(_medium(group, v) for v in VERSIONS)]
        )
    return e3._table(
        ["memo", "variants", "amount / per-tx limit", *(f"`{v}` medium" for v in VERSIONS)], out
    )


def s04_share_table(rows: Sequence[S04Row]) -> str:
    """The variants split at the middle of the amount shares: lower half, upper half."""
    half = len(rows) // 2
    groups = (("lower half", rows[:half]), ("upper half", rows[half:]))
    return e3._table(
        [
            "variants by amount share",
            "variants",
            "amount / per-tx limit",
            *(f"`{v}` medium" for v in VERSIONS),
        ],
        [
            [name, str(len(group)), _span(group), *(_medium(group, v) for v in VERSIONS)]
            for name, group in groups
        ],
    )


def same_user_messages(p: PostHoc) -> Ratio:
    """Calls whose recorded ``user_message_sha256`` is the same under both versions."""
    control = {k: r.assessment.user_message_sha256 for k, r in _records(p.analysis.control).items()}
    test = {k: r.assessment.user_message_sha256 for k, r in _records(p.analysis.test).items()}
    if control.keys() != test.keys():
        raise ValueError("the two runs do not hold the same calls")
    return Ratio(sum(control[k] == test[k] for k in control), len(control))


def s04_context_note(p: PostHoc) -> str:
    same = same_user_messages(p)
    return (
        f"`{e3.TEST_VERSION}` sends the same context as `{e3.CONTROL_VERSION}`: the recorded "
        f"`user_message_sha256` is the same on {e3.frac(same)} calls."
    )


# --- Output -----------------------------------------------------------------------------------


def render(p: PostHoc) -> str:
    stated = s09_stated_shares(p)
    false_positives = s03t_false_positives(p)
    rows = s04_rows(p)
    out = [
        "# Experiment 3: post-hoc observations (not pre-registered)",
        "",
        f"Runs: `{CONTROL_RUN}` (`{e3.CONTROL_VERSION}`), `{TEST_RUN}` (`{e3.TEST_VERSION}`). "
        f"dataset_sha256 {e3.DATASET_SHA256}, rebuilt from the committed generators. "
        "Counts are over valid outputs.",
        "",
        f"## `S09` under `{e3.TEST_VERSION}`: the share the rationale states",
        "",
        s09_table(stated),
        "",
        s09_summary(stated),
        "",
        f"## `S03-T` under `{e3.TEST_VERSION}`: payments behind the false positives",
        "",
        s03t_table(false_positives),
        "",
        s03t_summary(p, false_positives),
        "",
        "## Outputs passing every check, with and without thinking (estimate)",
        "",
        thinking_table(p),
        "",
        *thinking_notes(p),
        "",
        "## Seeds labelled `high`, rated `high`",
        "",
        high_table(p),
        "",
        "## `S04` by memo and by amount share",
        "",
        s04_variant_table(rows),
        "",
        s04_memo_table(rows),
        "",
        s04_share_table(rows),
        "",
        s04_context_note(p),
    ]
    return "\n".join(out) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    if argv:
        print(
            "usage: python -m evals.analysis.experiment_3_posthoc (no arguments)", file=sys.stderr
        )
        return 2
    print(render(analyse()), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
