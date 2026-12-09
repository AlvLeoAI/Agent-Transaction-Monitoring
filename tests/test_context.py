"""The assessor's bounded context: built in the pipeline, from the rules' own helpers."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import ValidationError

from agent_transaction_monitoring.assessment import ModelAssessment
from agent_transaction_monitoring.domain import (
    AssessmentContext,
    Mandate,
    PriorTransaction,
    Transaction,
    to_atomic,
)
from agent_transaction_monitoring.pipeline import assessment_context, monitor_transaction
from agent_transaction_monitoring.rules import window_transactions

T0 = datetime(2026, 3, 10, 12, 0, tzinfo=UTC)


def tx_at(mandate: Mandate, minutes_before: int, amount: int, **overrides: Any) -> Transaction:
    fields: dict[str, Any] = {
        "transaction_id": f"tx-{minutes_before:04d}",
        "agent_id": mandate.agent_id,
        "mandate_id": mandate.mandate_id,
        "counterparty_id": sorted(mandate.allowed_counterparties)[0],
        "amount": to_atomic(amount, "USDC"),
        "currency": "USDC",
        "initiated_at": T0 - timedelta(minutes=minutes_before),
    }
    return Transaction(**{**fields, **overrides})


def test_context_with_a_mandate_holds_exactly_the_rules_window(mandate: Mandate) -> None:
    current = tx_at(mandate, 0, 10)
    history = [
        tx_at(mandate, 30, 20),
        tx_at(mandate, 10, 30, memo="old memo"),
        tx_at(mandate, 60 * 24, 40),  # exactly one period earlier: aged out
        tx_at(mandate, 5, 50, mandate_id="m-other"),  # another mandate
        tx_at(mandate, 6, 60, agent_id="agent-other"),  # another agent
    ]
    context = assessment_context(current, {mandate.mandate_id: mandate}, history)

    expected = window_transactions(current, mandate, history)
    assert context.mandate == mandate
    assert [p.transaction_id for p in context.window] == [t.transaction_id for t in expected]
    assert [p.transaction_id for p in context.window] == ["tx-0030", "tx-0010"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"mandate_id": None},
        {"mandate_id": "m-unknown"},
        {"agent_id": "agent-other"},
        {"currency": "SIM-USDC"},
    ],
    ids=["no mandate id", "unknown mandate", "another agent's mandate", "other currency"],
)
def test_no_applicable_mandate_gives_an_empty_context(
    mandate: Mandate, overrides: dict[str, Any]
) -> None:
    current = tx_at(mandate, 0, 10, **overrides)
    history = [tx_at(mandate, 5, 20, **overrides)]
    context = assessment_context(current, {mandate.mandate_id: mandate}, history)
    assert context.mandate is None
    assert context.window == ()


def test_prior_transactions_carry_no_memo() -> None:
    assert "memo" not in PriorTransaction.model_fields


def test_context_refuses_another_agents_mandate(mandate: Mandate) -> None:
    # The transaction names the mandate, but the mandate belongs to another agent.
    current = tx_at(mandate, 0, 10, agent_id="agent-other")
    with pytest.raises(ValidationError, match="belong to the paying agent"):
        AssessmentContext.build(current, mandate, [])


def test_context_refuses_a_mandate_the_transaction_does_not_name(mandate: Mandate) -> None:
    for overrides in ({"mandate_id": None}, {"mandate_id": "m-other"}):
        current = tx_at(mandate, 0, 10, **overrides)
        with pytest.raises(ValueError, match="the one the transaction names"):
            AssessmentContext.build(current, mandate, [])


def test_context_refuses_a_mandate_in_another_currency(mandate: Mandate) -> None:
    current = tx_at(mandate, 0, 10, currency="SIM-USDC")
    with pytest.raises(ValueError, match="mandate must be in the transaction's currency"):
        AssessmentContext.build(current, mandate, [])


FOREIGN_PRIORS = {
    "another agent": ({"agent_id": "agent-other"}, "belong to the paying agent"),
    "another mandate": ({"mandate_id": "m-other"}, "under the context mandate"),
    "no mandate": ({"mandate_id": None}, "under the context mandate"),
    "another currency": ({"currency": "SIM-USDC"}, "transactions must be in the"),
    "the evaluated transaction": ({"transaction_id": "tx-0000"}, "evaluated transaction"),
}


@pytest.mark.parametrize(("overrides", "message"), FOREIGN_PRIORS.values(), ids=FOREIGN_PRIORS)
def test_context_refuses_a_prior_payment_that_is_not_the_agents_own(
    mandate: Mandate, overrides: dict[str, Any], message: str
) -> None:
    current = tx_at(mandate, 0, 10)
    prior = [tx_at(mandate, 30, 20), tx_at(mandate, 10, 30, **overrides)]
    with pytest.raises(ValueError, match=message):
        AssessmentContext.build(current, mandate, prior)


def test_context_without_a_mandate_has_no_window(mandate: Mandate) -> None:
    current = tx_at(mandate, 0, 10)
    with pytest.raises(ValidationError, match="no window"):
        AssessmentContext.build(current, None, [tx_at(mandate, 5, 20)])


def test_window_must_be_oldest_first_and_not_after_the_transaction(mandate: Mandate) -> None:
    current = tx_at(mandate, 0, 10)
    with pytest.raises(ValidationError, match="oldest first"):
        AssessmentContext.build(current, mandate, [tx_at(mandate, 5, 1), tx_at(mandate, 9, 1)])
    future = tx_at(mandate, -5, 1)
    with pytest.raises(ValidationError, match="after the evaluated"):
        AssessmentContext.build(current, mandate, [future])


def test_summary_reports_raw_facts(mandate: Mandate) -> None:
    current = tx_at(mandate, 0, 10)
    allowed = sorted(mandate.allowed_counterparties)
    prior = [
        tx_at(mandate, 100, 40),
        tx_at(mandate, 90, 10, counterparty_id=allowed[-1]),  # gap 10 min
        tx_at(mandate, 60, 25),  # gap 30 min
        tx_at(mandate, 40, 30),  # gap 20 min
        tx_at(mandate, 39, 5),  # gap 1 min
    ]
    s = AssessmentContext.build(current, mandate, prior).summary()
    assert s.transaction_count == 5
    assert s.total_amount == to_atomic(110, "USDC")
    assert (s.min_amount, s.max_amount) == (to_atomic(5, "USDC"), to_atomic(40, "USDC"))
    assert s.distinct_counterparties == len({allowed[0], allowed[-1]})
    assert s.interval_min == timedelta(minutes=1)
    # Four gaps (1, 10, 20, 30 min): the lower median is an observed gap, 10 min.
    assert s.interval_median == timedelta(minutes=10)
    assert s.interval_max == timedelta(minutes=30)
    assert s.since_previous == timedelta(minutes=39)


@pytest.mark.parametrize("count", [0, 1])
def test_summary_leaves_out_what_too_few_payments_cannot_give(mandate: Mandate, count: int) -> None:
    current = tx_at(mandate, 0, 10)
    prior = [tx_at(mandate, 15, 20)][:count]
    s = AssessmentContext.build(current, mandate, prior).summary()
    assert s.transaction_count == count
    assert (s.interval_min, s.interval_median, s.interval_max) == (None, None, None)
    assert (s.min_amount is None) == (count == 0)
    assert (s.since_previous is None) == (count == 0)


class RecordingAssessor:
    def __init__(self) -> None:
        self.contexts: list[AssessmentContext] = []

    def assess(
        self,
        tx: Transaction,
        findings: Any,
        alert_ids: Any,
        context: AssessmentContext,
    ) -> ModelAssessment:
        self.contexts.append(context)
        raise _Stop


class _Stop(Exception):
    pass


def test_pipeline_hands_the_assessor_the_context_it_computed(
    structuring_transactions: list[Transaction], mandate: Mandate
) -> None:
    *history, current = structuring_transactions
    mandates = {mandate.mandate_id: mandate}
    assessor = RecordingAssessor()
    with pytest.raises(_Stop):
        monitor_transaction(current, mandates, history, now=T0, assessor=assessor)
    assert assessor.contexts == [assessment_context(current, mandates, history)]
