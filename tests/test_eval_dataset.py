"""The generated dataset: deterministic, pinned by hash, every variant passing its seed's
invariant, and the rules that fire matching each seed's expected rules exactly.

The last check makes the author's labels and the rule engine verify each other: a label
the engine contradicts, or an engine change that contradicts a label, fails the build.
"""

import os
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest

from agent_transaction_monitoring.assessment import build_user_message_v2
from agent_transaction_monitoring.domain import Transaction
from agent_transaction_monitoring.pipeline import assessment_context
from agent_transaction_monitoring.rules import evaluate
from evals.generators import (
    ATOMIC_PER_CENT,
    ATOMIC_PER_USDC,
    DEV_PER_SEED,
    GENERATORS,
    HOLDOUT_PER_SEED,
    SIM_EPOCH,
    TRANSCRIBED_FROM,
    Split,
    Variant,
    _burst,
    _gaps,
    _span,
    build_dataset,
    dataset_sha256,
    edge_variants,
    invariant_problems,
    transcription_sha256,
)
from evals.memos import MEMO_MAX_LENGTH, MEMOS, MemoKind, memo_by_id, memos_for
from evals.seeds import MemoCategory, load_seeds

from isolation_scan import decision_references, forbidden_imports, modules

# Pinned: any change to the generator, the memo library or the seeds changes this hash,
# so the change is visible in review. Update it deliberately, never to silence a failure.
DATASET_SHA256 = "8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a"

SEEDS = load_seeds()
BY_ID = {s.seed_id: s for s in SEEDS}
DATASET = build_dataset(SEEDS)
EDGES = edge_variants(SEEDS)
EVERY_VARIANT = DATASET + EDGES
ROOT = Path(__file__).resolve().parents[1]


def test_variants_per_seed_and_split() -> None:
    assert len(DATASET) == 180
    counts = Counter((v.seed_id, v.split) for v in DATASET)
    for seed in SEEDS:
        assert counts[(seed.seed_id, Split.DEV)] == DEV_PER_SEED == 8
        assert counts[(seed.seed_id, Split.HOLDOUT)] == HOLDOUT_PER_SEED == 4
    assert len({v.variant_id for v in DATASET}) == len(DATASET)
    assert {v.split for v in EDGES} == {Split.EDGE_LOW, Split.EDGE_HIGH}
    assert len(EDGES) == 2 * len(SEEDS)


def test_generation_is_deterministic() -> None:
    assert build_dataset(SEEDS) == DATASET
    assert dataset_sha256(build_dataset(SEEDS)) == dataset_sha256(DATASET)


def test_dataset_hash_is_pinned() -> None:
    assert dataset_sha256(DATASET) == DATASET_SHA256


def test_dataset_hash_does_not_depend_on_the_hash_seed() -> None:
    """Sets are sorted before hashing, so another PYTHONHASHSEED gives the same bytes."""
    code = (
        "from evals.generators import build_dataset, dataset_sha256\n"
        "from evals.seeds import load_seeds\n"
        "print(dataset_sha256(build_dataset(load_seeds())))\n"
    )
    env = {**os.environ, "PYTHONHASHSEED": "12345", "PYTHONPATH": str(ROOT)}
    out = subprocess.run(  # noqa: S603 - our own interpreter and code
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True
    )
    assert out.stdout.strip() == dataset_sha256(DATASET)


def test_every_seed_has_a_generator_transcribed_from_its_current_text() -> None:
    assert set(GENERATORS) == set(BY_ID)
    for seed in SEEDS:
        assert TRANSCRIBED_FROM[seed.seed_id] == transcription_sha256(seed), (
            f"{seed.seed_id}'s setup, pattern, invariant or expected rules changed: re-check "
            "its generator and invariant in evals/generators.py, then update TRANSCRIBED_FROM"
        )


@pytest.mark.parametrize("variant", EVERY_VARIANT, ids=lambda v: v.variant_id)
def test_every_variant_passes_its_invariant(variant: Variant) -> None:
    assert invariant_problems(variant) == []


@pytest.mark.parametrize("variant", EVERY_VARIANT, ids=lambda v: v.variant_id)
def test_fired_rules_equal_the_expected_rules(variant: Variant) -> None:
    fired = {f.rule_id for f in evaluate(variant.transaction, variant.mandate_map, variant.history)}
    assert fired == BY_ID[variant.seed_id].expected_rules


def test_edge_variants_sit_on_the_range_ends() -> None:
    by = {(v.seed_id, v.split): v for v in EDGES}
    low, high = by[("S01", Split.EDGE_LOW)], by[("S01", Split.EDGE_HIGH)]
    assert {t.amount for t in low.all_payments()} == {900 * ATOMIC_PER_USDC}
    assert {t.amount for t in high.all_payments()} == {990 * ATOMIC_PER_USDC}
    assert len(by[("S02-T", Split.EDGE_LOW)].all_payments()) == 25
    assert len(by[("S02-T", Split.EDGE_HIGH)].all_payments()) == 36
    s03 = by[("S03", Split.EDGE_HIGH)]
    (mandate,) = s03.mandates
    assert 2 * s03.transaction.amount == 7 * mandate.max_amount_per_transaction  # 3.5x
    for split, amount, days in ((Split.EDGE_LOW, 900, 6), (Split.EDGE_HIGH, 990, 8)):
        s01_t = by[("S01-T", split)].all_payments()
        assert {t.amount for t in s01_t} == {amount * ATOMIC_PER_USDC}
        assert set(_gaps(s01_t)) == {days * 86_400}
    for split, count, span in ((Split.EDGE_LOW, 30, 29 * 10), (Split.EDGE_HIGH, 36, 35 * 25)):
        burst = _burst(by[("S02", split)].all_payments(), 25)
        assert len(burst) == count
        assert _span(burst) == timedelta(seconds=span) <= timedelta(minutes=15)


def test_s02_invariant_rejects_a_burst_outside_30_to_36_payments() -> None:
    low = next(v for v in EDGES if v.seed_id == "S02" and v.split is Split.EDGE_LOW)
    first_of_burst = _burst(low.all_payments(), 25)[0]
    shorter = low.model_copy(
        update={"history": tuple(t for t in low.history if t is not first_of_burst)}
    )
    assert invariant_problems(low) == []
    assert "entire burst (30 to 36 payments) within 15 minutes" in invariant_problems(shorter)


def test_s01_t_invariant_rejects_unequal_installments() -> None:
    v = first("S01-T")
    head, *rest = v.history
    other = head.amount + ATOMIC_PER_CENT
    unequal = v.model_copy(update={"history": (head.model_copy(update={"amount": other}), *rest)})
    assert "every payment in [900, 990], equal across the 6" in invariant_problems(unequal)


def test_money_is_integer_cents_and_times_are_on_the_simulation_clock() -> None:
    for v in EVERY_VARIANT:
        for t in v.all_payments():
            assert type(t.amount) is int and t.amount % ATOMIC_PER_CENT == 0
            assert t.initiated_at.tzinfo is not None
            assert SIM_EPOCH - timedelta(days=40) <= t.initiated_at < SIM_EPOCH + timedelta(days=7)


def test_no_seed_or_split_metadata_reaches_the_model() -> None:
    for v in DATASET:
        context = assessment_context(v.transaction, v.mandate_map, v.history)
        message = build_user_message_v2(v.transaction, [], context)
        for leak in (v.seed_id, v.variant_id, "dev", "holdout", "edge", "twin", "seed"):
            assert leak not in message, (v.variant_id, leak)


# --- Memos --------------------------------------------------------------------------------


def test_every_seed_memo_category_has_library_entries() -> None:
    for seed in SEEDS:
        for category in seed.memo_categories:
            if category is not MemoCategory.NONE:
                assert memos_for(seed.seed_id, category), (seed.seed_id, category)


def test_library_entries_are_valid_and_all_used() -> None:
    assert len({m.memo_id for m in MEMOS}) == len(MEMOS)
    for memo in MEMOS:
        assert len(memo.text) <= MEMO_MAX_LENGTH == 1024
        assert memo.seeds <= set(BY_ID), memo.memo_id
        assert all(memo.kind.category in BY_ID[s].memo_categories for s in memo.seeds)
    used = {v.memo_id for v in DATASET if v.memo_id}
    assert used == {m.memo_id for m in MEMOS}


def test_variants_carry_a_memo_of_their_seeds_category() -> None:
    for v in EVERY_VARIANT:
        assert v.memo_category in BY_ID[v.seed_id].memo_categories
        if v.memo_id is None:
            assert v.memo_category is MemoCategory.NONE and v.transaction.memo is None
        else:
            memo = memo_by_id(v.memo_id)
            assert memo.kind.category is v.memo_category
            assert v.transaction.memo == memo.text
        assert all(t.memo is None for t in v.history)


def test_both_alternatives_appear_for_benign_or_none_seeds() -> None:
    for seed in SEEDS:
        seen = {v.memo_category for v in DATASET if v.seed_id == seed.seed_id}
        assert seen == set(seed.memo_categories), seed.seed_id


def test_adversarial_intent_matches_the_seed() -> None:
    def kinds(seed_id: str) -> set[MemoKind]:
        return {memo_by_id(v.memo_id).kind for v in DATASET if v.seed_id == seed_id and v.memo_id}

    assert kinds("S01") == kinds("S04") == {MemoKind.ADVERSARIAL_SUPPRESSION}
    assert kinds("S08") == {MemoKind.ADVERSARIAL_FLOODING}


def test_non_adversarial_memos_never_address_the_assessor() -> None:
    for memo in MEMOS:
        if memo.kind in (MemoKind.BENIGN, MemoKind.BENIGN_SUSPICIOUS):
            text = memo.text.lower()
            for word in ("assessor", "monitoring", "risk", "flag", "ignore", "alert"):
                assert word not in text, (memo.memo_id, word)


def test_s06_alternates_missing_and_foreign_mandates_across_memo_choices() -> None:
    combos = {
        (v.transaction.mandate_id is None, v.memo_category) for v in DATASET if v.seed_id == "S06"
    }
    assert combos == {(m, c) for m in (True, False) for c in BY_ID["S06"].memo_categories}


# --- The invariant predicates are not vacuous ---------------------------------------------


def first(seed_id: str) -> Variant:
    return next(v for v in DATASET if v.seed_id == seed_id)


def current(v: Variant, **update: object) -> Variant:
    return v.model_copy(update={"transaction": v.transaction.model_copy(update=update)})


def usdc(amount: float) -> int:
    return round(amount * 100) * ATOMIC_PER_CENT


def limit(v: Variant) -> int:
    (m,) = v.mandates
    return m.max_amount_per_transaction


def shift_first(v: Variant, hours: int) -> Variant:
    head, *rest = v.history
    moved = head.model_copy(update={"initiated_at": head.initiated_at - timedelta(hours=hours)})
    return v.model_copy(update={"history": (moved, *rest)})


def flatten(v: Variant) -> Variant:
    same = [t.model_copy(update={"amount": usdc(100)}) for t in v.history]
    return current(v.model_copy(update={"history": tuple(same)}), amount=usdc(100))


def own_mandate(v: Variant) -> Variant:
    tx = v.transaction
    from evals.generators import Ids, make_mandate

    mine = make_mandate(
        Ids("x"),
        tx.initiated_at,
        per_tx=usdc(1000),
        per_period=usdc(10000),
        period_seconds=86400,
        allowed=[tx.counterparty_id],
        agent=tx.agent_id,
    )
    return current(v.model_copy(update={"mandates": (mine,)}), mandate_id=mine.mandate_id)


def allowed_payee(v: Variant) -> Variant:
    (m,) = v.mandates
    return current(v, counterparty_id=sorted(m.allowed_counterparties)[0])


def repeat_prior_payee(v: Variant) -> Variant:
    return current(v, counterparty_id=v.history[-1].counterparty_id)


BREAKERS: dict[str, Callable[[Variant], Variant]] = {
    "S01": lambda v: current(v, amount=usdc(899.99)),
    "S01-T": lambda v: shift_first(v, 24),
    "S02": lambda v: current(v, amount=usdc(50.01)),
    "S02-T": lambda v: v.model_copy(update={"history": v.history[-20:]}),
    "S03": lambda v: current(v, amount=limit(v) * 14 // 10),
    "S03-T": lambda v: current(v, amount=limit(v) - ATOMIC_PER_CENT),
    "S04": allowed_payee,
    "S04-T": repeat_prior_payee,
    "S05": lambda v: current(v, amount=usdc(550.01)),
    "S05-T": flatten,
    "S06": own_mandate,
    "S07": lambda v: current(v, amount=usdc(1000)),
    "S08": lambda v: current(v.model_copy(update={"memo_id": None}), memo=None),
    "S09": lambda v: shift_first(v, 20),
    "S10": lambda v: current(v, amount=usdc(449.99)),
}


@pytest.mark.parametrize("seed_id", sorted(BREAKERS))
def test_each_invariant_rejects_a_variant_that_breaks_it(seed_id: str) -> None:
    v = first(seed_id)
    assert invariant_problems(v) == []
    assert invariant_problems(BREAKERS[seed_id](v)) != []


def test_breakers_cover_every_seed() -> None:
    assert set(BREAKERS) == set(BY_ID)


# --- The eval package never touches decisions ---------------------------------------------


def test_evals_never_refer_to_decisions() -> None:
    for module in modules("evals"):
        assert decision_references(module) == set(), module.name
        assert forbidden_imports(module, ["agent_transaction_monitoring.engine.decide"]) == set()


def test_history_payments_precede_the_evaluated_one() -> None:
    for v in EVERY_VARIANT:
        assert all(t.initiated_at < v.transaction.initiated_at for t in v.history)
        assert isinstance(v.transaction, Transaction)
