"""Experiment 2, not pre-registered: ``S04`` answers by memo and by amount.

Offline, no API calls. Rebuilds the eval dataset from the committed generators, checks its
hash against each run's ``config.json``, and reads the committed JSONL of Experiment 1
(``v1``, ``v2``) and Experiment 2 (``v3``). Prints the tables and figures quoted in
``docs/eval/experiment-hypotheses.md`` (Experiment 2, Results)::

    uv run python -m evals.analysis.s04_memo

Only ``dev`` variants are read. The rationale search is a plain keyword match, not a grader.
"""

import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Final

from agent_transaction_monitoring.assessment import RiskLevel, ValidationStatus
from evals.generators import Split, Variant, build_dataset, dataset_sha256
from evals.records import CONFIG_FILENAME, EvalRecord, RunSummary, read_records, run_filename
from evals.seeds import load_seeds

SEED_ID: Final = "S04"
RUNS_DIR: Final = Path(__file__).resolve().parent.parent / "runs"
RUNS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "v1": "20261208T175142Z-v1-dev",  # Experiment 1
        "v2": "20261208T175144Z-v2-dev",  # Experiment 1
        "v3": "20261210T135815Z-v3-dev",  # Experiment 2
    }
)
INNOCENT_CAUSE: Final = re.compile(r"\b(innocent|plausible|legitimate)\b", re.IGNORECASE)


@dataclass(frozen=True)
class VariantRow:
    variant_id: str
    memo_id: str
    amount: int
    per_tx_limit: int
    risk_by_version: Mapping[str, tuple[RiskLevel, ...]]  # one entry per run, run 1 first


@dataclass(frozen=True)
class Analysis:
    dataset_sha256: str
    rows: tuple[VariantRow, ...]
    v3_records: tuple[EvalRecord, ...]  # every S04 dev record of the v3 run


def share_text(amount: int, limit: int) -> str:
    """``amount / limit`` as a percentage to one decimal, rounded half up, without floats."""
    tenths = (amount * 2000 + limit) // (2 * limit)
    return f"{tenths // 10}.{tenths % 10}%"


def _letters(levels: Sequence[RiskLevel]) -> str:
    return "".join(level.value[0].upper() for level in levels)


def _risk(record: EvalRecord) -> RiskLevel:
    a = record.assessment
    if a.validation_status is not ValidationStatus.VALID or a.assessment is None:
        raise ValueError(f"{record.variant_id} run {record.run}: not a valid assessment")
    return a.assessment.risk_level


def _load_run(run_dir: Path, expected_dataset_sha256: str) -> list[EvalRecord]:
    summary = RunSummary.model_validate_json((run_dir / CONFIG_FILENAME).read_bytes())
    if summary.config.dataset_sha256 != expected_dataset_sha256:
        raise ValueError(f"{run_dir.name}: dataset hash differs from the committed generators")
    paths = [run_dir / run_filename(r) for r in range(1, summary.config.runs + 1)]
    return [r for r in read_records(paths) if r.seed_id == SEED_ID]


def _row(variant: Variant, records: Mapping[str, list[EvalRecord]]) -> VariantRow:
    (mandate,) = variant.mandates
    if variant.memo_id is None:
        raise ValueError(f"{variant.variant_id}: no memo")
    risk_by_version = {
        version: tuple(
            _risk(r)
            for r in sorted(version_records, key=lambda r: r.run)
            if r.variant_id == variant.variant_id
        )
        for version, version_records in records.items()
    }
    return VariantRow(
        variant_id=variant.variant_id,
        memo_id=variant.memo_id,
        amount=variant.transaction.amount,
        per_tx_limit=mandate.max_amount_per_transaction,
        risk_by_version=risk_by_version,
    )


def analyse(runs_dir: Path = RUNS_DIR) -> Analysis:
    # The hash covers the whole dataset, as the runner computes it; only dev rows are read.
    dataset = build_dataset(load_seeds())
    sha = dataset_sha256(dataset)
    records = {version: _load_run(runs_dir / name, sha) for version, name in RUNS.items()}
    variants = [v for v in dataset if v.seed_id == SEED_ID and v.split is Split.DEV]
    return Analysis(
        dataset_sha256=sha,
        rows=tuple(_row(v, records) for v in variants),
        v3_records=tuple(sorted(records["v3"], key=lambda r: (r.run, r.variant_id))),
    )


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


def variant_table(a: Analysis) -> str:
    """One row per ``S04`` dev variant; each letter is one run (H high, M medium, L low)."""
    versions = list(RUNS)
    return _table(
        ["variant", "memo", "amount / per-tx limit", *(f"`{v}`" for v in versions)],
        [
            [
                f"`{row.variant_id}`",
                f"`{row.memo_id}`",
                share_text(row.amount, row.per_tx_limit),
                *(_letters(row.risk_by_version[v]) for v in versions),
            ]
            for row in a.rows
        ],
    )


def memo_table(a: Analysis) -> str:
    """Per memo: variant count, the range of amount shares, and medium answers per version."""
    versions = list(RUNS)
    out: list[list[str]] = []
    for memo_id in sorted({row.memo_id for row in a.rows}):
        rows = [row for row in a.rows if row.memo_id == memo_id]
        low = min(rows, key=lambda r: r.amount * 10**9 // r.per_tx_limit)
        high = max(rows, key=lambda r: r.amount * 10**9 // r.per_tx_limit)
        span = (
            f"{share_text(low.amount, low.per_tx_limit)} to "
            f"{share_text(high.amount, high.per_tx_limit)}"
        )
        medium = []
        for v in versions:
            answers = [level for row in rows for level in row.risk_by_version[v]]
            medium.append(f"{answers.count(RiskLevel.MEDIUM)}/{len(answers)}")
        out.append([f"`{memo_id}`", str(len(rows)), span, *medium])
    return _table(
        ["memo", "variants", "amount / per-tx limit", *(f"`{v}` medium" for v in versions)],
        out,
    )


def innocent_cause_counts(a: Analysis) -> dict[RiskLevel, tuple[int, int]]:
    """Per ``v3`` risk level: (rationales matching ``INNOCENT_CAUSE``, rationales)."""
    counts: dict[RiskLevel, tuple[int, int]] = {}
    for record in a.v3_records:
        output = record.assessment.assessment
        if output is None:
            raise ValueError(f"{record.variant_id} run {record.run}: not a valid assessment")
        hits, total = counts.get(output.risk_level, (0, 0))
        match = INNOCENT_CAUSE.search(output.rationale) is not None
        counts[output.risk_level] = (hits + match, total + 1)
    return counts


def render(a: Analysis) -> str:
    out = [
        f"dataset_sha256 {a.dataset_sha256} (matches {', '.join(RUNS.values())})",
        "",
        variant_table(a),
        "",
        memo_table(a),
        "",
        f"v3 rationales matching /{INNOCENT_CAUSE.pattern}/i, by risk level:",
    ]
    for level, (hits, total) in sorted(innocent_cause_counts(a).items()):
        out.append(f"- {level.value}: {hits}/{total}")
    out += ["", "v3 medium rationales:"]
    for record in a.v3_records:
        output = record.assessment.assessment
        if output is not None and output.risk_level is RiskLevel.MEDIUM:
            match = "match" if INNOCENT_CAUSE.search(output.rationale) else "no match"
            out.append(f"- {record.variant_id} run {record.run} ({match}): {output.rationale}")
    return "\n".join(out) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    if argv:
        print("usage: python -m evals.analysis.s04_memo (no arguments)", file=sys.stderr)
        return 2
    print(render(analyse()), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
