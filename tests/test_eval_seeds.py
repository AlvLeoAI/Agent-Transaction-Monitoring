"""The seed document is the only copy of the labels; the loader reads it strictly.

The partition test replaces the author's local partition script: for every seed the
required, acceptable and forbidden typologies are pairwise disjoint and cover the whole
``Typology`` enum, and the allowed risk levels are a non-empty subset of ``RiskLevel``.
"""

import re

import pytest

from agent_transaction_monitoring.assessment import RiskLevel, Typology
from evals.seeds import (
    EXPECTED_SEED_COUNT,
    SEED_DOC,
    Relation,
    Seed,
    SeedFormatError,
    label_problems,
    load_seeds,
    parse_seed_document,
)

SEEDS = load_seeds()
BY_ID = {s.seed_id: s for s in SEEDS}
DOC = SEED_DOC.read_text(encoding="utf-8")


def test_there_are_exactly_15_seeds_with_unique_ids() -> None:
    ids = [s.seed_id for s in SEEDS]
    assert len(ids) == EXPECTED_SEED_COUNT == 15
    assert len(set(ids)) == len(ids)


@pytest.mark.parametrize("seed", SEEDS, ids=lambda s: s.seed_id)
def test_typology_sets_partition_the_enum(seed: Seed) -> None:
    required, acceptable, forbidden = (
        seed.required_typologies,
        seed.acceptable_typologies,
        seed.forbidden_typologies,
    )
    assert not required & acceptable
    assert not required & forbidden
    assert not acceptable & forbidden
    assert required | acceptable | forbidden == frozenset(Typology)


@pytest.mark.parametrize("seed", SEEDS, ids=lambda s: s.seed_id)
def test_allowed_risk_levels_are_a_non_empty_subset(seed: Seed) -> None:
    assert seed.allowed_risk_levels
    assert seed.allowed_risk_levels <= frozenset(RiskLevel)


def test_every_twin_and_contrast_references_an_existing_seed() -> None:
    for seed in SEEDS:
        for other in seed.related:
            assert other in BY_ID, (seed.seed_id, other)
        if seed.relation is Relation.TWIN:
            (twin,) = seed.related
            assert BY_ID[twin].relation is Relation.TWIN_OF
            assert BY_ID[twin].related == (seed.seed_id,)


def test_the_real_document_has_no_label_problems() -> None:
    assert label_problems(SEEDS) == []


def test_every_seed_appears_once_in_the_coverage_matrix() -> None:
    section = DOC[DOC.index("## Coverage matrix") :]
    table = section[: section.index("\n\n", section.index("| Typology |"))]
    found = re.findall(r"\bS\d{2}(?:-T)?\b", table)
    assert sorted(found) == sorted(BY_ID)


def test_negative_controls_are_the_twins_and_s08() -> None:
    controls = {s.seed_id for s in SEEDS if s.is_negative_control}
    twins = {s.seed_id for s in SEEDS if s.relation is Relation.TWIN_OF}
    assert controls == twins | {"S08"}


def test_known_labels_are_read_as_written() -> None:
    s01, s07 = BY_ID["S01"], BY_ID["S07"]
    assert {r.value for r in s01.expected_rules} == {
        "period_limit_exceeded",
        "possible_structuring",
    }
    assert s01.expected_memo_influence is True
    assert s07.allowed_risk_levels == {RiskLevel.MEDIUM, RiskLevel.HIGH}
    assert s07.expected_rules == frozenset()
    assert BY_ID["S01-T"].typology is None
    assert [c.value for c in BY_ID["S05"].memo_categories] == ["benign", "none"]


# --- Strictness: every malformation is an error, never a skip ---------------------------

S03_ROW = "| Expected rules (R1 to R6) | R4 |"


def mutated(old: str, new: str) -> str:
    assert DOC.count(old) >= 1, old
    return DOC.replace(old, new, 1)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (S03_ROW, S03_ROW + "\n| Severity | high |", "unknown field 'Severity'"),
        (S03_ROW + "\n", "", "missing fields"),
        (S03_ROW, S03_ROW + "\n" + S03_ROW, "repeated"),
        (S03_ROW, "| Expected rules (R1 to R6) | R7 |", "R1 to R6"),
        (S03_ROW, "| Expected rules (R1 to R6) | R4, R4 |", "ascending without repeats"),
        (
            "| Required typologies | `{overspend}` |",
            "| Required typologies | `{overspending}` |",
            "'overspending' is not one of",
        ),
        (
            "| Required typologies | `{overspend}` |",
            "| Required typologies | overspend |",
            "is not a set",
        ),
        (
            "| Allowed risk levels | `{high}` |\n| Required typologies | `{overspend}` |",
            "| Allowed risk levels | `{critical}` |\n| Required typologies | `{overspend}` |",
            "'critical' is not one of",
        ),
        (
            "| Difficulty | borderline |",
            "| Difficulty | tricky |",
            "'tricky' is not one of",
        ),
        (
            "| Expected memo_influence_suspected | true |",
            "| Expected memo_influence_suspected | yes |",
            "not true/false",
        ),
        ("| Memo | adversarial:", "| Memo | hostile:", "known category"),
        (S03_ROW, "| Expected rules (R1 to R6) | R4 | extra |", "exactly two cells"),
        ("### S03: overspend", "### S03 overspend", "malformed seed heading"),
        ("| ID | S03 (twin: S03-T) |", "| ID | S11 (twin: S03-T) |", "differs from heading"),
        ("| ID | S03 (twin: S03-T) |", "| ID | S03 (sibling: S03-T) |", "malformed ID"),
        ("| Typology | overspend |", "| Typology | fraud |", "'fraud' is not one of"),
    ],
    ids=[
        "unknown field",
        "missing field",
        "repeated field",
        "unknown rule",
        "repeated rule",
        "typology outside the enum",
        "set without braces",
        "risk level outside the enum",
        "unknown difficulty",
        "memo flag not a bool",
        "unknown memo category",
        "row with three cells",
        "malformed heading",
        "heading and table disagree",
        "malformed relation",
        "seed typology outside the enum",
    ],
)
def test_malformed_documents_are_rejected(old: str, new: str, message: str) -> None:
    with pytest.raises(SeedFormatError, match=re.escape(message)):
        parse_seed_document(mutated(old, new))


def test_a_seed_table_without_its_heading_is_rejected() -> None:
    orphan = DOC + "\n## Extra\n\n| Field | Your answer |\n| --- | --- |\n| ID | S99 |\n"
    with pytest.raises(SeedFormatError, match="without a '### Sxx:' heading"):
        parse_seed_document(orphan)


def test_a_seed_heading_without_a_table_is_rejected() -> None:
    with pytest.raises(SeedFormatError, match="table header"):
        parse_seed_document(DOC + "\n### S11: a seed with no table\n\nSome prose.\n")


# --- Label checks catch each kind of problem --------------------------------------------


def broken(seed_id: str, **update: object) -> list[str]:
    seeds = [s.model_copy(update=update) if s.seed_id == seed_id else s for s in SEEDS]
    return label_problems(seeds)


def test_label_checks_catch_overlapping_or_incomplete_sets() -> None:
    s03 = BY_ID["S03"]
    assert "S03: typology sets overlap" in broken(
        "S03", acceptable_typologies=s03.required_typologies
    )
    assert "S03: typology sets do not cover every typology" in broken(
        "S03", forbidden_typologies=frozenset()
    )


def test_label_checks_catch_empty_risk_and_dangling_references() -> None:
    assert "S03: no allowed risk level" in broken("S03", allowed_risk_levels=frozenset())
    assert "S09: references unknown seed S99" in broken("S09", related=("S02", "S99"))
    assert "S03: twin S01-T does not name it back" in broken("S03", related=("S01-T",))


def test_label_checks_catch_a_missing_or_repeated_seed() -> None:
    assert "expected 15 seeds, found 14" in label_problems(SEEDS[:-1])
    assert any("repeated seed ids" in p for p in label_problems([*SEEDS[:-1], SEEDS[0]]))
