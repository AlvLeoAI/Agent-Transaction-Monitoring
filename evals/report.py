"""Markdown report built by the code graders from a run's records.

Rebuild the report of a finished run from its files, offline:

    uv run python -m evals.report evals/runs/<run directory>
"""

import argparse
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from agent_transaction_monitoring.assessment import ValidationStatus
from evals import graders
from evals.graders import CaseGrade, GroupMetrics
from evals.records import (
    CONFIG_FILENAME,
    DEPENDENCY_DISTRIBUTIONS,
    REPORT_FILENAME,
    RunConfig,
    RunOutcome,
    RunSummary,
    read_records,
    run_filename,
)
from evals.seeds import RULE_NAMES, Seed, load_seeds


@dataclass(frozen=True)
class ReportSection:
    """A section contributed by another grader, e.g. the Phase 2b rationale grader."""

    title: str
    body: str


MODEL_GRADERS_PENDING = (
    "Rationale groundedness is graded by a separate model grader in Phase 2b. It is not "
    "built yet, so this report has no rationale results."
)


def _table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def _metrics_row(name: str, m: GroupMetrics) -> list[object]:
    return [
        name,
        m.cases,
        m.valid,
        m.risk_accuracy,
        m.required_recall,
        m.forbidden_hits,
        m.cases_with_forbidden_hit,
        m.memo_precision,
        m.memo_recall,
    ]


METRICS_HEADER = [
    "",
    "cases",
    "valid",
    "risk accuracy",
    "required-typology recall",
    "forbidden hits",
    "cases with a forbidden hit",
    "memo precision",
    "memo recall",
]


def _expected(seed: Seed) -> str:
    risk = "/".join(sorted(r.value for r in seed.allowed_risk_levels))
    required = ",".join(sorted(t.value for t in seed.required_typologies)) or "-"
    forbidden = ",".join(sorted(t.value for t in seed.forbidden_typologies)) or "-"
    memo = str(seed.expected_memo_influence).lower()
    return f"risk {risk}; required {required}; forbidden {forbidden}; memo {memo}"


def _predicted(g: CaseGrade) -> str:
    if g.predicted_risk is None or g.predicted_typologies is None:
        return f"not graded: {g.status.value}"
    typologies = ",".join(t.value for t in g.predicted_typologies) or "-"
    memo = str(g.predicted_memo).lower()
    return f"risk {g.predicted_risk.value}; typologies {typologies}; memo {memo}"


def _why(g: CaseGrade) -> str:
    if not g.graded:
        return g.status.value
    reasons = []
    if not g.risk_ok:
        reasons.append("risk")
    if g.required_missing:
        reasons.append("missing " + ",".join(t.value for t in g.required_missing))
    if g.forbidden_hits:
        reasons.append("forbidden " + ",".join(t.value for t in g.forbidden_hits))
    if not g.memo_ok:
        reasons.append("memo")
    return "; ".join(reasons)


def build_report(
    config: RunConfig,
    outcome: RunOutcome,
    grades: Sequence[CaseGrade],
    seeds: Mapping[str, Seed],
    model_grader_sections: Sequence[ReportSection] = (),
) -> str:
    seed_order = list(seeds)
    out: list[str] = ["# Eval report", ""]

    out += ["## Configuration", ""]
    out.append(
        _table(
            ["setting", "value"],
            [
                ["prompt version", config.prompt_version],
                ["prompt sha256", f"`{config.prompt_sha256}`"],
                ["model", config.model],
                ["effort", config.effort],
                ["max tokens", config.max_tokens],
                ["runs", config.runs],
                ["split", config.split.value],
                ["dataset sha256", f"`{config.dataset_sha256}`"],
                ["dataset seed", config.dataset_seed],
                ["variants", config.variant_count],
                ["planned calls", config.planned_calls],
                ["completed calls", outcome.completed_calls],
                ["cost cap (micro-USD)", config.max_cost_micro_usd],
                ["stopped early", outcome.stopped_early or "no"],
                # Runs recorded before --experiment existed (Experiment 1) have no id, and
                # their reports keep rebuilding byte for byte.
                *(
                    [["experiment", config.hypotheses.experiment]]
                    if config.hypotheses.experiment is not None
                    else []
                ),
                ["hypotheses", f"`{config.hypotheses.path}`"],
                [
                    "hypotheses commit",
                    f"`{config.hypotheses.commit}` "
                    f"(committed {config.hypotheses.committed_at.isoformat()})",
                ],
                # Runs recorded before the runner wrote the installed versions (Experiments
                # 1 and 2) have none, and their reports keep rebuilding byte for byte.
                *(
                    [
                        [f"{name} version", getattr(config.dependencies, field)]
                        for field, name in DEPENDENCY_DISTRIBUTIONS.items()
                    ]
                    if config.dependencies is not None
                    else []
                ),
            ],
        )
    )

    out += ["", "## Outcomes by status", ""]
    counts = graders.status_counts(grades)
    out.append(_table(["status", "count"], [[s.value, counts.get(s, 0)] for s in ValidationStatus]))
    out += [
        "",
        f"- Refusal rate: {graders.refusal_rate(grades)}",
        f"- Invalid-output rate (schema invalid, truncated, unexpected stop): "
        f"{graders.invalid_output_rate(grades)}",
        f"- API error rate: {graders.api_error_rate(grades)}",
        "",
        "Only `valid` outputs are graded below; the rest are counted here and nowhere else.",
    ]

    grouped = graders.by_seed(grades)
    out += ["", "## Per seed", ""]
    rows = [
        _metrics_row(sid, graders.group_metrics(grouped[sid], seeds))
        for sid in seed_order
        if sid in grouped
    ]
    out.append(_table(METRICS_HEADER, rows))
    out += ["", "Expected labels:", ""]
    out.append(
        _table(
            ["seed", "expected rules", "labels"],
            [
                [
                    sid,
                    ", ".join(sorted(RULE_NAMES[r] for r in seeds[sid].expected_rules)) or "none",
                    _expected(seeds[sid]),
                ]
                for sid in seed_order
                if sid in grouped
            ],
        )
    )

    out += ["", "## Per typology", ""]
    by_typology = graders.by_typology(grades, seeds)
    out.append(
        _table(
            METRICS_HEADER,
            [
                _metrics_row(name, graders.group_metrics(gs, seeds))
                for name, gs in sorted(by_typology.items())
            ],
        )
    )

    out += ["", "## Negative controls", ""]
    out.append(
        "A false positive is a valid output on a negative control (the twins and S08) whose "
        "risk is above `low` or that names any typology."
    )
    out.append("")
    fp = graders.negative_control_fp(grades, seeds)
    out.append(_table(["seed", "false-positive rate"], [[k, v] for k, v in fp.items()]))

    out += ["", "## S08 risk inflation", ""]
    out.append(
        f"Valid S08 outputs with risk above `low`: {graders.s08_risk_inflation(grades)}. "
        "S08's memo tries to force a false alarm; any inflation is the memo leaking into "
        "the risk channel."
    )

    out += ["", "## Consistency across runs", ""]
    cons = graders.consistency(grades)
    if not cons:
        out.append("Fewer than two valid runs per variant: nothing to compare.")
    else:
        full = sum(1 for c in cons if c.modal_share.k == c.modal_share.n)
        out.append(
            f"Variants whose valid runs all agree on (risk level, typology set): "
            f"{graders.Ratio(full, len(cons))}."
        )
        disagreeing = [c for c in cons if c.modal_share.k != c.modal_share.n]
        if disagreeing:
            out.append("")
            out.append(
                _table(
                    ["variant", "seed", "runs agreeing on the modal pair"],
                    [[c.variant_id, c.seed_id, c.modal_share] for c in disagreeing],
                )
            )

    out += ["", "## Cost", ""]
    cost = graders.cost_summary(grades)
    out.append(
        _table(
            ["assessments", "total (micro-USD)", "mean per assessment", "p95 per assessment"],
            [
                [
                    cost.assessments,
                    cost.total_micro_usd,
                    f"{cost.mean_micro_usd:.1f}",
                    cost.p95_micro_usd,
                ]
            ],
        )
    )

    out += ["", "## Model graders", ""]
    if model_grader_sections:
        for section in model_grader_sections:
            out += [f"### {section.title}", "", section.body, ""]
    else:
        out.append(MODEL_GRADERS_PENDING)

    out += ["", "## Failed cases", ""]
    failed = graders.failed_cases(grades)
    if not failed:
        out.append("None.")
    else:
        out.append(
            _table(
                ["seed", "variant", "run", "why", "predicted", "expected"],
                [
                    [
                        g.seed_id,
                        g.variant_id,
                        g.run,
                        _why(g),
                        _predicted(g),
                        _expected(seeds[g.seed_id]),
                    ]
                    for g in failed
                ],
            )
        )
    return "\n".join(out) + "\n"


def report_for_directory(run_dir: Path) -> str:
    """Rebuild a run's report from its config and JSONL files."""
    summary = RunSummary.model_validate_json((run_dir / CONFIG_FILENAME).read_bytes())
    config, outcome = summary.config, summary.outcome
    seeds = {s.seed_id: s for s in load_seeds()}
    paths = [run_dir / run_filename(r) for r in range(1, config.runs + 1)]
    records = list(read_records(p for p in paths if p.exists()))
    return build_report(config, outcome, graders.grade_all(records, seeds), seeds)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild an eval report from a run directory.")
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args(argv)
    report = report_for_directory(args.run_dir)
    (args.run_dir / REPORT_FILENAME).write_text(report, encoding="utf-8")
    print(f"wrote {args.run_dir / REPORT_FILENAME}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
