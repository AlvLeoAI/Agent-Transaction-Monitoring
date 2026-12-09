"""End-to-end monitoring of one transaction.

Order matters and is the point of this module: rules run, alerts are raised and decisions
are made first, from rule findings alone. Only then, and only for a transaction that raised
an alert, is the optional assessor asked for advisory evidence. The assessment is attached
to the result next to the decisions; nothing here passes it back into ``decide``.

The assessor's context (the governing mandate and the rolling window) is computed here,
with the rule engine's own helpers, and handed over as a plain domain object, so the model
side never imports the rules.
"""

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Protocol

from agent_transaction_monitoring.assessment import ModelAssessment
from agent_transaction_monitoring.domain import (
    Alert,
    AlertDecision,
    AssessmentContext,
    FrozenModel,
    Identifier,
    Mandate,
    Transaction,
)
from agent_transaction_monitoring.engine import decide, raise_alerts
from agent_transaction_monitoring.rules import (
    Finding,
    applicable_mandate,
    evaluate,
    window_transactions,
)


class Assessor(Protocol):
    def assess(
        self,
        tx: Transaction,
        findings: Sequence[tuple[str, str]],
        alert_ids: Sequence[str],
        context: AssessmentContext,
    ) -> ModelAssessment: ...


def assessment_context(
    tx: Transaction, mandates: Mapping[str, Mandate], history: Sequence[Transaction]
) -> AssessmentContext:
    """The mandate that governs ``tx`` and the prior payments in its rolling window.

    Uses the same helpers as the rules, so the model sees the window R5 and R6 measured.
    With no applicable mandate (R1) the context is empty: never another agent's mandate.
    """
    mandate = applicable_mandate(tx, mandates)
    if mandate is None:
        return AssessmentContext.build(tx, None, ())
    return AssessmentContext.build(tx, mandate, window_transactions(tx, mandate, history))


def finding_pairs(findings: Sequence[Finding]) -> list[tuple[str, str]]:
    """Findings as the assessor receives them: ``(rule_id, detail)`` pairs."""
    return [(f.rule_id.value, f.detail) for f in findings]


class MonitoringResult(FrozenModel):
    transaction_id: Identifier
    findings: tuple[Finding, ...]
    alerts: tuple[Alert, ...]
    decisions: tuple[AlertDecision, ...]
    assessment: ModelAssessment | None


def monitor_transaction(
    tx: Transaction,
    mandates: Mapping[str, Mandate],
    history: Sequence[Transaction],
    *,
    now: datetime,
    assessor: Assessor | None = None,
) -> MonitoringResult:
    findings = tuple(evaluate(tx, mandates, history))
    alerts = tuple(raise_alerts(findings, tx.agent_id, now))
    decisions = tuple(decide(alert, now) for alert in alerts)

    assessment = None
    if assessor is not None and alerts:
        assessment = assessor.assess(
            tx,
            finding_pairs(findings),
            [a.alert_id for a in alerts],
            assessment_context(tx, mandates, history),
        )
    return MonitoringResult(
        transaction_id=tx.transaction_id,
        findings=findings,
        alerts=alerts,
        decisions=decisions,
        assessment=assessment,
    )
