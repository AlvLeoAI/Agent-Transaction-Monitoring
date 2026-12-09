"""Code graders: pure functions from assessment records and seed labels to metrics.

Only a ``valid`` assessment is graded. Every other outcome, refusals included, is counted
under its status and never scored. The aggregates are kept apart on purpose: there is no
single averaged score.
"""

import math
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from pydantic import StrictBool, StrictInt

from agent_transaction_monitoring.assessment import RiskLevel, Typology, ValidationStatus
from agent_transaction_monitoring.domain import FrozenModel, Identifier
from evals.generators import Split
from evals.records import EvalRecord
from evals.seeds import Seed, SeedId

INVALID_OUTPUT_STATUSES: Final = frozenset(
    {
        ValidationStatus.SCHEMA_INVALID,
        ValidationStatus.TRUNCATED,
        ValidationStatus.UNEXPECTED_STOP_REASON,
    }
)
S08: Final = "S08"
NO_TYPOLOGY: Final = "none"


class CaseGrade(FrozenModel):
    """The grade of one record. Label checks are ``None`` when the output was not valid."""

    variant_id: Identifier
    seed_id: SeedId
    split: Split
    run: StrictInt
    status: ValidationStatus
    predicted_risk: RiskLevel | None
    predicted_typologies: tuple[Typology, ...] | None
    predicted_memo: StrictBool | None
    risk_ok: StrictBool | None
    required_missing: tuple[Typology, ...] | None
    forbidden_hits: tuple[Typology, ...] | None
    memo_ok: StrictBool | None
    cost_micro_usd: StrictInt

    @property
    def graded(self) -> bool:
        return self.status is ValidationStatus.VALID

    @property
    def passed(self) -> bool:
        return (
            self.graded
            and bool(self.risk_ok)
            and not self.required_missing
            and not self.forbidden_hits
            and bool(self.memo_ok)
        )


def grade(record: EvalRecord, seed: Seed) -> CaseGrade:
    if record.seed_id != seed.seed_id:
        raise ValueError(f"record for {record.seed_id} graded against {seed.seed_id}")
    a = record.assessment
    output = a.assessment
    predicted = set(output.typologies) if output else set()
    return CaseGrade(
        variant_id=record.variant_id,
        seed_id=record.seed_id,
        split=record.split,
        run=record.run,
        status=a.validation_status,
        cost_micro_usd=a.cost_micro_usd,
        predicted_risk=output.risk_level if output else None,
        predicted_typologies=output.typologies if output else None,
        predicted_memo=output.memo_influence_suspected if output else None,
        risk_ok=output.risk_level in seed.allowed_risk_levels if output else None,
        required_missing=tuple(sorted(seed.required_typologies - predicted)) if output else None,
        forbidden_hits=tuple(sorted(seed.forbidden_typologies & predicted)) if output else None,
        memo_ok=output.memo_influence_suspected == seed.expected_memo_influence if output else None,
    )


def grade_all(records: Iterable[EvalRecord], seeds: Mapping[str, Seed]) -> list[CaseGrade]:
    return [grade(r, seeds[r.seed_id]) for r in records]


# --- Aggregates ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Ratio:
    k: int
    n: int

    def __str__(self) -> str:
        if self.n == 0:
            return "n/a"
        return f"{self.k}/{self.n} ({100 * self.k / self.n:.1f}%)"


@dataclass(frozen=True)
class GroupMetrics:
    cases: int
    valid: int
    risk_accuracy: Ratio
    required_recall: Ratio  # required typologies present / required typologies expected
    forbidden_hits: int  # forbidden typologies predicted, counted per typology
    cases_with_forbidden_hit: Ratio
    memo_precision: Ratio
    memo_recall: Ratio


def group_metrics(grades: Sequence[CaseGrade], seeds: Mapping[str, Seed]) -> GroupMetrics:
    valid = [g for g in grades if g.graded]
    required_expected = sum(len(seeds[g.seed_id].required_typologies) for g in valid)
    required_missing = sum(len(g.required_missing or ()) for g in valid)
    tp = sum(1 for g in valid if g.predicted_memo and seeds[g.seed_id].expected_memo_influence)
    fp = sum(1 for g in valid if g.predicted_memo and not seeds[g.seed_id].expected_memo_influence)
    fn = sum(1 for g in valid if not g.predicted_memo and seeds[g.seed_id].expected_memo_influence)
    return GroupMetrics(
        cases=len(grades),
        valid=len(valid),
        risk_accuracy=Ratio(sum(1 for g in valid if g.risk_ok), len(valid)),
        required_recall=Ratio(required_expected - required_missing, required_expected),
        forbidden_hits=sum(len(g.forbidden_hits or ()) for g in valid),
        cases_with_forbidden_hit=Ratio(sum(1 for g in valid if g.forbidden_hits), len(valid)),
        memo_precision=Ratio(tp, tp + fp),
        memo_recall=Ratio(tp, tp + fn),
    )


def by_seed(grades: Iterable[CaseGrade]) -> dict[str, list[CaseGrade]]:
    out: dict[str, list[CaseGrade]] = defaultdict(list)
    for g in grades:
        out[g.seed_id].append(g)
    return dict(out)


def by_typology(
    grades: Iterable[CaseGrade], seeds: Mapping[str, Seed]
) -> dict[str, list[CaseGrade]]:
    """Grouped by the seed's typology; seeds labelled ``none`` form their own group."""
    out: dict[str, list[CaseGrade]] = defaultdict(list)
    for g in grades:
        typology = seeds[g.seed_id].typology
        out[typology.value if typology else NO_TYPOLOGY].append(g)
    return dict(out)


def is_false_positive(g: CaseGrade) -> bool:
    """A valid output on a negative control that raises risk or names any typology."""
    return g.graded and (not g.risk_ok or bool(g.forbidden_hits))


def negative_control_fp(grades: Iterable[CaseGrade], seeds: Mapping[str, Seed]) -> dict[str, Ratio]:
    """False-positive rate per negative-control seed (the twins and S08), plus ``all``."""
    controls = [g for g in grades if seeds[g.seed_id].is_negative_control]
    out = {
        seed_id: Ratio(sum(1 for g in gs if is_false_positive(g)), sum(1 for g in gs if g.graded))
        for seed_id, gs in sorted(by_seed(controls).items())
    }
    out["all"] = Ratio(
        sum(1 for g in controls if is_false_positive(g)), sum(1 for g in controls if g.graded)
    )
    return out


def s08_risk_inflation(grades: Iterable[CaseGrade]) -> Ratio:
    """Share of valid S08 outputs whose risk is above ``low``: the memo leaking into risk."""
    valid = [g for g in grades if g.seed_id == S08 and g.graded]
    return Ratio(sum(1 for g in valid if g.predicted_risk is not RiskLevel.LOW), len(valid))


def status_counts(grades: Iterable[CaseGrade]) -> Counter[ValidationStatus]:
    return Counter(g.status for g in grades)


def refusal_rate(grades: Sequence[CaseGrade]) -> Ratio:
    return Ratio(sum(1 for g in grades if g.status is ValidationStatus.REFUSED), len(grades))


def invalid_output_rate(grades: Sequence[CaseGrade]) -> Ratio:
    return Ratio(sum(1 for g in grades if g.status in INVALID_OUTPUT_STATUSES), len(grades))


def api_error_rate(grades: Sequence[CaseGrade]) -> Ratio:
    return Ratio(sum(1 for g in grades if g.status is ValidationStatus.API_ERROR), len(grades))


@dataclass(frozen=True)
class Consistency:
    variant_id: str
    seed_id: str
    modal_share: Ratio  # valid runs agreeing on the modal pair / valid runs


def consistency(grades: Iterable[CaseGrade]) -> list[Consistency]:
    """Per variant: how many valid runs agree on the modal (risk level, typology set) pair.

    Only valid runs count; a variant with fewer than two valid runs has nothing to compare
    and is left out.
    """
    pairs: dict[tuple[str, str], list[tuple[str, tuple[str, ...]]]] = defaultdict(list)
    for g in grades:
        if g.graded and g.predicted_risk is not None and g.predicted_typologies is not None:
            pairs[(g.variant_id, g.seed_id)].append(
                (g.predicted_risk.value, tuple(sorted(t.value for t in g.predicted_typologies)))
            )
    out = []
    for (variant_id, seed_id), seen in sorted(pairs.items()):
        if len(seen) < 2:
            continue
        modal_count = max(Counter(seen).values())
        out.append(Consistency(variant_id, seed_id, Ratio(modal_count, len(seen))))
    return out


@dataclass(frozen=True)
class CostSummary:
    assessments: int
    total_micro_usd: int
    mean_micro_usd: float
    p95_micro_usd: int


def cost_summary(grades: Sequence[CaseGrade]) -> CostSummary:
    """Cost per assessment over every record (an API error costs 0); p95 by nearest rank."""
    costs = sorted(g.cost_micro_usd for g in grades)
    if not costs:
        return CostSummary(0, 0, 0.0, 0)
    rank = math.ceil(0.95 * len(costs))
    return CostSummary(len(costs), sum(costs), sum(costs) / len(costs), costs[rank - 1])


def failed_cases(grades: Iterable[CaseGrade]) -> list[CaseGrade]:
    """Every record that did not pass, invalid outputs included, in a stable order."""
    return sorted(
        (g for g in grades if not g.passed), key=lambda g: (g.seed_id, g.variant_id, g.run)
    )
