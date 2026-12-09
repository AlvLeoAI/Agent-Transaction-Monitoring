"""Domain contracts for agent transaction monitoring.

All models are immutable (frozen), reject unknown fields, and use strict typing so that
values such as ``"100"`` or ``100.0`` are never silently coerced into amounts.

Money is always an integer count of atomic units. Each supported currency has its decimal
scale in ``CURRENCY_DECIMALS``, e.g. ``1_500_000`` == 1.5 USDC (six decimals). Floats are
never accepted for amounts, and currencies outside that table are rejected.

Core principle: alert decisions are application-owned. ``AlertDecision.decided_by`` has no
value for a model; model output, when it is introduced, is stored separately and can only
influence a decision through application policy.
"""

import hashlib
import itertools
import statistics
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from enum import StrEnum
from types import MappingProxyType
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
    model_validator,
)

# Single source of truth for supported currencies and their decimal scale.
CURRENCY_DECIMALS: Mapping[str, int] = MappingProxyType(
    {
        "USDC": 6,
        "SIM-USDC": 6,  # synthetic test asset
    }
)


class UnsupportedCurrencyError(ValueError):
    pass


def currency_decimals(currency: str) -> int:
    """Return the decimal scale for a supported currency."""
    try:
        return CURRENCY_DECIMALS[currency]
    except KeyError:
        raise UnsupportedCurrencyError(f"unsupported currency: {currency!r}") from None


def atomic_units_per_unit(currency: str) -> int:
    # int ** int is typed as Any (a negative exponent yields a float); scales are never negative.
    return int(10 ** currency_decimals(currency))


def to_atomic(whole_units: int, currency: str) -> int:
    """Convert a whole number of currency units to atomic units (no fractional input)."""
    return whole_units * atomic_units_per_unit(currency)


def _supported_currency(code: str) -> str:
    currency_decimals(code)
    return code


IDENTIFIER_MAX_LENGTH = 128
Identifier = Annotated[
    str,
    StringConstraints(
        min_length=1, max_length=IDENTIFIER_MAX_LENGTH, pattern=r"^[A-Za-z0-9_.:-]+$"
    ),
]


HASHED_KEY_MARKER = "sha256-"


def derived_id(prefix: str, key: str) -> str:
    """A deterministic identifier for something derived from ``key``, e.g. an alert id.

    Returns ``<prefix>:<key>`` when that fits in ``IDENTIFIER_MAX_LENGTH``, so ids stay
    readable. Otherwise the key is replaced by its SHA-256, which keeps the id deterministic
    and within the limit for any valid key: a 128-character transaction id must still get
    an alert, not a validation error.

    The two forms never collide. A key that itself starts with ``sha256-`` always takes the
    hashed form, so ``<prefix>:sha256-<hex>`` is produced only by hashing: without that rule,
    the key ``"sha256-" + sha256(long_key)`` would map to the same id as ``long_key``.
    """
    readable = f"{prefix}:{key}"
    if len(readable) <= IDENTIFIER_MAX_LENGTH and not key.startswith(HASHED_KEY_MARKER):
        return readable
    hashed = f"{prefix}:{HASHED_KEY_MARKER}{hashlib.sha256(key.encode('utf-8')).hexdigest()}"
    if len(hashed) > IDENTIFIER_MAX_LENGTH:
        raise ValueError(f"prefix too long for a derived identifier: {prefix!r}")
    return hashed


CurrencyCode = Annotated[str, AfterValidator(_supported_currency)]
# Required free text: surrounding whitespace is stripped, so blank strings are rejected.
RequiredText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]
PositiveAtomicAmount = Annotated[StrictInt, Field(gt=0)]


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class AgentIdentity(FrozenModel):
    """An autonomous agent and the operator accountable for it (Know-Your-Agent)."""

    agent_id: Identifier
    operator_id: Identifier
    display_name: Annotated[str, StringConstraints(min_length=1, max_length=200)]
    registered_at: AwareDatetime


# A mandate period longer than a leap year is a configuration error, not a policy.
MAX_PERIOD_SECONDS = 366 * 24 * 60 * 60


class Mandate(FrozenModel):
    """Operator-approved spending scope for one agent."""

    mandate_id: Identifier
    agent_id: Identifier
    operator_id: Identifier
    currency: CurrencyCode
    max_amount_per_transaction: PositiveAtomicAmount
    max_amount_per_period: PositiveAtomicAmount
    period_seconds: Annotated[StrictInt, Field(gt=0, le=MAX_PERIOD_SECONDS)]
    allowed_counterparties: frozenset[Identifier] = Field(
        description="Counterparties the agent may pay. Empty means none are allowed."
    )
    valid_from: AwareDatetime
    valid_until: AwareDatetime

    @model_validator(mode="after")
    def _check_bounds(self) -> Self:
        if self.valid_until <= self.valid_from:
            raise ValueError("valid_until must be after valid_from")
        if self.max_amount_per_transaction > self.max_amount_per_period:
            raise ValueError("max_amount_per_transaction cannot exceed max_amount_per_period")
        return self

    def is_active_at(self, moment: datetime) -> bool:
        return self.valid_from <= moment < self.valid_until


class Transaction(FrozenModel):
    """A payment initiated by an agent.

    ``memo`` is free text supplied by the agent or counterparty. It is untrusted input and
    must never be interpreted as instructions (see docs/threat-model.md).
    """

    transaction_id: Identifier
    agent_id: Identifier
    mandate_id: Identifier | None
    counterparty_id: Identifier
    amount: PositiveAtomicAmount
    currency: CurrencyCode
    initiated_at: AwareDatetime
    memo: Annotated[str, StringConstraints(max_length=1024)] | None = None


class PriorTransaction(FrozenModel):
    """A prior payment as the assessor may see it: structured fields only.

    There is deliberately no ``memo`` field, so a historical memo cannot reach the model
    even by mistake (deferred "sleeper" prompt injection, threat model T1).
    """

    transaction_id: Identifier
    initiated_at: AwareDatetime
    amount: PositiveAtomicAmount
    counterparty_id: Identifier

    @classmethod
    def of(cls, tx: Transaction) -> Self:
        return cls(
            transaction_id=tx.transaction_id,
            initiated_at=tx.initiated_at,
            amount=tx.amount,
            counterparty_id=tx.counterparty_id,
        )


NonNegativeCount = Annotated[StrictInt, Field(ge=0)]


class WindowSummary(FrozenModel):
    """Raw facts about the prior transactions in the rolling window, never verdicts.

    Amounts are atomic units in the transaction's currency. Intervals are between
    consecutive prior transactions; ``interval_median`` is the lower median, so it is
    always an interval that actually occurred. A value that needs more transactions than
    the window holds is ``None``.
    """

    transaction_count: NonNegativeCount
    total_amount: NonNegativeCount
    min_amount: PositiveAtomicAmount | None
    max_amount: PositiveAtomicAmount | None
    distinct_counterparties: NonNegativeCount
    interval_min: timedelta | None
    interval_median: timedelta | None
    interval_max: timedelta | None
    since_previous: timedelta | None


class AssessmentContext(FrozenModel):
    """Bounded context for the assessor, built outside the model side (``pipeline.py``).

    ``mandate`` is the mandate that governs the transaction, or ``None`` when none does
    (R1). It can only be the paying agent's own mandate: the validator refuses any other,
    so another agent's limits or allow-list never reach the model. ``window`` holds every
    prior transaction in the mandate's rolling window, oldest first; it is empty when there
    is no mandate, because the window is defined by the mandate's period.
    """

    agent_id: Identifier
    evaluated_at: AwareDatetime
    mandate: Mandate | None
    window: tuple[PriorTransaction, ...]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.mandate is None and self.window:
            raise ValueError("a context without a mandate has no window")
        if self.mandate is not None and self.mandate.agent_id != self.agent_id:
            raise ValueError("the context mandate must belong to the paying agent")
        times = [p.initiated_at for p in self.window]
        if times != sorted(times):
            raise ValueError("window must be oldest first")
        if any(t > self.evaluated_at for t in times):
            raise ValueError("window transactions cannot be after the evaluated transaction")
        return self

    @classmethod
    def build(cls, tx: Transaction, mandate: Mandate | None, prior: Sequence[Transaction]) -> Self:
        """Context for ``tx`` from its governing mandate and the window's prior payments.

        Refuses anything that cannot be ``tx``'s own: a mandate other than the one ``tx``
        names or in another currency, and a prior payment by another agent, under another
        mandate, in another currency, or that is ``tx`` itself. ``PriorTransaction`` drops
        those fields, so this is the last point where they can be checked.
        """
        if mandate is not None:
            if mandate.mandate_id != tx.mandate_id:
                raise ValueError("the context mandate must be the one the transaction names")
            if mandate.currency != tx.currency:
                raise ValueError("the context mandate must be in the transaction's currency")
        for t in prior:
            if t.transaction_id == tx.transaction_id:
                raise ValueError("the window cannot contain the evaluated transaction")
            if t.agent_id != tx.agent_id:
                raise ValueError("window transactions must belong to the paying agent")
            if mandate is not None and t.mandate_id != mandate.mandate_id:
                raise ValueError("window transactions must be under the context mandate")
            if t.currency != tx.currency:
                raise ValueError("window transactions must be in the transaction's currency")
        return cls(
            agent_id=tx.agent_id,
            evaluated_at=tx.initiated_at,
            mandate=mandate,
            window=tuple(PriorTransaction.of(t) for t in prior),
        )

    def summary(self) -> WindowSummary:
        amounts = [p.amount for p in self.window]
        times = [p.initiated_at for p in self.window]
        intervals = sorted(b - a for a, b in itertools.pairwise(times))
        return WindowSummary(
            transaction_count=len(self.window),
            total_amount=sum(amounts),
            min_amount=min(amounts, default=None),
            max_amount=max(amounts, default=None),
            distinct_counterparties=len({p.counterparty_id for p in self.window}),
            interval_min=intervals[0] if intervals else None,
            interval_median=statistics.median_low(intervals) if intervals else None,
            interval_max=intervals[-1] if intervals else None,
            since_previous=self.evaluated_at - times[-1] if times else None,
        )


class AlertSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Alert(FrozenModel):
    """An alert raised by a deterministic rule over one or more transactions."""

    alert_id: Identifier
    rule_id: Identifier
    agent_id: Identifier
    transaction_ids: Annotated[tuple[Identifier, ...], Field(min_length=1)]
    severity: AlertSeverity
    reason: RequiredText
    raised_at: AwareDatetime


class AlertOutcome(StrEnum):
    ESCALATE = "escalate"
    DISMISS = "dismiss"
    NEEDS_REVIEW = "needs_review"


class DecisionSource(StrEnum):
    """Who owns a decision. There is deliberately no ``MODEL`` member."""

    RULE_ENGINE = "rule_engine"
    APPLICATION_POLICY = "application_policy"
    HUMAN_REVIEWER = "human_reviewer"


class AlertDecision(FrozenModel):
    """The application-owned outcome for an alert.

    ``rationale`` is required for every outcome, so a dismissal always records why.
    """

    alert_id: Identifier
    outcome: AlertOutcome
    decided_by: DecisionSource
    rationale: RequiredText
    decided_at: AwareDatetime
