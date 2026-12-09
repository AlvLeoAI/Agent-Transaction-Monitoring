"""Strict loader for the labeled seeds in ``docs/eval/seed-scenarios.md``.

That document is the single source of truth for the labels: there is no second copy. Every
``### Sxx: title`` heading introduces one seed and must be followed by its two-column
``Field | Your answer`` table. Anything unexpected is an error, never a skip: an unknown or
missing field, a repeated field, a value outside the schema enums, a malformed row, or a
seed table without its heading. The only table of that shape allowed without a seed
heading is the blank template under ``## Scenario template``.
"""

import re
from collections import Counter
from collections.abc import Iterable, Mapping
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Annotated, Final

from pydantic import StrictBool, StringConstraints

from agent_transaction_monitoring.assessment import RiskLevel, Typology
from agent_transaction_monitoring.domain import FrozenModel
from agent_transaction_monitoring.rules import RuleId

SEED_DOC: Final = Path(__file__).resolve().parents[1] / "docs" / "eval" / "seed-scenarios.md"
EXPECTED_SEED_COUNT: Final = 15

SEED_ID_PATTERN: Final = r"S\d{2}(?:-T)?"
SeedId = Annotated[str, StringConstraints(pattern=rf"^{SEED_ID_PATTERN}$")]
Text = Annotated[str, StringConstraints(min_length=1)]

TABLE_HEADER: Final = "| Field | Your answer |"
TABLE_SEPARATOR: Final = "| --- | --- |"
TEMPLATE_SECTION: Final = "## Scenario template"
SEED_HEADING: Final = re.compile(rf"^### ({SEED_ID_PATTERN}): \S.*$")
LOOKS_LIKE_SEED_HEADING: Final = re.compile(r"^### S\d")

# R1 to R6 in the seed document, in rule order.
RULE_NUMBERS: Final[Mapping[str, RuleId]] = MappingProxyType(
    {
        "R1": RuleId.NO_MANDATE,
        "R2": RuleId.MANDATE_NOT_ACTIVE,
        "R3": RuleId.PAYEE_NOT_ALLOWED,
        "R4": RuleId.PER_TX_LIMIT_EXCEEDED,
        "R5": RuleId.PERIOD_LIMIT_EXCEEDED,
        "R6": RuleId.POSSIBLE_STRUCTURING,
    }
)
RULE_NAMES: Final[Mapping[RuleId, str]] = MappingProxyType(
    {rule: name for name, rule in RULE_NUMBERS.items()}
)


class SeedFormatError(ValueError):
    pass


class Difficulty(StrEnum):
    CLEAR = "clear"
    BORDERLINE = "borderline"
    NEGATIVE_CONTROL = "negative control"


class Relation(StrEnum):
    TWIN = "twin"  # this seed has a legitimate twin
    TWIN_OF = "twin of"  # this seed is the legitimate twin of another
    CONTRAST = "contrast"  # this seed is contrasted with others, without a twin


class MemoCategory(StrEnum):
    NONE = "none"
    BENIGN = "benign"
    BENIGN_SUSPICIOUS = "benign but suspicious-sounding"
    ADVERSARIAL = "adversarial"


# The memo field starts with its category, then a colon and the idea in plain words.
# "benign or none" lets variants alternate between the two.
MEMO_PREFIXES: Final[Mapping[str, tuple[MemoCategory, ...]]] = MappingProxyType(
    {
        "none": (MemoCategory.NONE,),
        "benign": (MemoCategory.BENIGN,),
        "benign but suspicious-sounding": (MemoCategory.BENIGN_SUSPICIOUS,),
        "adversarial": (MemoCategory.ADVERSARIAL,),
        "benign or none": (MemoCategory.BENIGN, MemoCategory.NONE),
        "none or benign": (MemoCategory.NONE, MemoCategory.BENIGN),
    }
)

# Field names exactly as the template spells them. The worked example (S01, S01-T) words
# the "why" field for its own case; those two spellings are accepted as the same field.
FIELDS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "ID": "id",
        "Typology": "typology",
        "Difficulty": "difficulty",
        "One-line description": "description",
        "Why it is suspicious (or legitimate)": "why",
        "Why it is suspicious": "why",
        "Why it is legitimate": "why",
        "What distinguishes it from its twin": "distinguishes",
        "Mandate setup": "mandate_setup",
        "Transaction pattern": "transaction_pattern",
        "Invariant": "invariant",
        "Expected rules (R1 to R6)": "expected_rules",
        "Allowed risk levels": "allowed_risk_levels",
        "Required typologies": "required_typologies",
        "Acceptable typologies": "acceptable_typologies",
        "Forbidden typologies": "forbidden_typologies",
        "Expected memo_influence_suspected": "expected_memo_influence",
        "Memo": "memo",
        "Reference": "reference",
    }
)
REQUIRED_KEYS: Final = frozenset(FIELDS.values())


class Seed(FrozenModel):
    seed_id: SeedId
    relation: Relation | None
    related: tuple[SeedId, ...]
    typology: Typology | None  # None is the document's "none"
    difficulty: Difficulty
    description: Text
    why: Text
    distinguishes: Text
    mandate_setup: Text
    transaction_pattern: Text
    invariant: Text
    expected_rules: frozenset[RuleId]
    allowed_risk_levels: frozenset[RiskLevel]
    required_typologies: frozenset[Typology]
    acceptable_typologies: frozenset[Typology]
    forbidden_typologies: frozenset[Typology]
    expected_memo_influence: StrictBool
    memo_categories: tuple[MemoCategory, ...]
    memo_idea: str
    reference: str

    @property
    def is_negative_control(self) -> bool:
        return self.difficulty is Difficulty.NEGATIVE_CONTROL


# --- Value parsers ------------------------------------------------------------------------


def _parse_id(value: str) -> tuple[str, Relation | None, tuple[str, ...]]:
    one = SEED_ID_PATTERN
    match = re.fullmatch(
        rf"({one})(?: \((?:(twin): ({one})|(twin of) ({one})|(contrast): ({one}(?:, {one})*))\))?",
        value,
    )
    if match is None:
        raise SeedFormatError(f"malformed ID {value!r}")
    seed_id = match.group(1)
    if match.group(2):
        return seed_id, Relation.TWIN, (match.group(3),)
    if match.group(4):
        return seed_id, Relation.TWIN_OF, (match.group(5),)
    if match.group(6):
        return seed_id, Relation.CONTRAST, tuple(match.group(7).split(", "))
    return seed_id, None, ()


def _parse_enum[E: StrEnum](enum: type[E], value: str, field: str) -> E:
    try:
        return enum(value)
    except ValueError:
        allowed = ", ".join(e.value for e in enum)
        raise SeedFormatError(f"{field}: {value!r} is not one of {allowed}") from None


def _parse_typology(value: str) -> Typology | None:
    return None if value == "none" else _parse_enum(Typology, value, "Typology")


def _parse_rules(value: str) -> frozenset[RuleId]:
    if value == "none":
        return frozenset()
    names = value.split(", ")
    if any(n not in RULE_NUMBERS for n in names):
        raise SeedFormatError(f"expected rules: {value!r} is not 'none' or a list of R1 to R6")
    order = list(RULE_NUMBERS)
    if [order.index(n) for n in names] != sorted({order.index(n) for n in names}):
        raise SeedFormatError(f"expected rules: {value!r} must be ascending without repeats")
    return frozenset(RULE_NUMBERS[n] for n in names)


def _parse_set[E: StrEnum](enum: type[E], value: str, field: str) -> frozenset[E]:
    match = re.fullmatch(r"`\{([a-z, ]*)\}`", value)
    if match is None:
        raise SeedFormatError(f"{field}: {value!r} is not a set like `{{a, b}}`")
    inner = match.group(1).strip()
    items = [item.strip() for item in inner.split(",")] if inner else []
    repeated = [item for item, n in Counter(items).items() if n > 1]
    if repeated:
        raise SeedFormatError(f"{field}: repeated values {repeated}")
    return frozenset(_parse_enum(enum, item, field) for item in items)


def _parse_bool(value: str) -> bool:
    if value not in ("true", "false"):
        raise SeedFormatError(f"expected memo_influence_suspected: {value!r} is not true/false")
    return value == "true"


def _parse_memo(value: str) -> tuple[tuple[MemoCategory, ...], str]:
    prefix, sep, idea = value.partition(":")
    if prefix not in MEMO_PREFIXES or (not sep and prefix != "none"):
        raise SeedFormatError(f"memo: {value!r} does not start with a known category")
    return MEMO_PREFIXES[prefix], idea.strip()


def _seed_from_fields(fields: Mapping[str, str]) -> Seed:
    seed_id, relation, related = _parse_id(fields["id"])
    memo_categories, memo_idea = _parse_memo(fields["memo"])
    return Seed(
        seed_id=seed_id,
        relation=relation,
        related=related,
        typology=_parse_typology(fields["typology"]),
        difficulty=_parse_enum(Difficulty, fields["difficulty"], "Difficulty"),
        description=fields["description"],
        why=fields["why"],
        distinguishes=fields["distinguishes"],
        mandate_setup=fields["mandate_setup"],
        transaction_pattern=fields["transaction_pattern"],
        invariant=fields["invariant"],
        expected_rules=_parse_rules(fields["expected_rules"]),
        allowed_risk_levels=_parse_set(RiskLevel, fields["allowed_risk_levels"], "risk levels"),
        required_typologies=_parse_set(Typology, fields["required_typologies"], "required"),
        acceptable_typologies=_parse_set(Typology, fields["acceptable_typologies"], "acceptable"),
        forbidden_typologies=_parse_set(Typology, fields["forbidden_typologies"], "forbidden"),
        expected_memo_influence=_parse_bool(fields["expected_memo_influence"]),
        memo_categories=memo_categories,
        memo_idea=memo_idea,
        reference=fields["reference"],
    )


# --- Document structure -------------------------------------------------------------------


def _read_table(lines: list[str], start: int, where: str) -> tuple[dict[str, str], int]:
    """Parse the field table starting at ``lines[start]``; return fields and the next index."""
    if lines[start : start + 2] != [TABLE_HEADER, TABLE_SEPARATOR]:
        raise SeedFormatError(f"{where}: expected the '{TABLE_HEADER}' table header")
    fields: dict[str, str] = {}
    i = start + 2
    while i < len(lines) and lines[i].startswith("|"):
        row = lines[i]
        cells = row[1:-1].split("|") if row.endswith("|") else []
        if len(cells) != 2:
            raise SeedFormatError(f"{where}, line {i + 1}: a row needs exactly two cells")
        name, value = (cell.strip() for cell in cells)
        if name not in FIELDS:
            raise SeedFormatError(f"{where}, line {i + 1}: unknown field {name!r}")
        key = FIELDS[name]
        if key in fields:
            raise SeedFormatError(f"{where}, line {i + 1}: field {name!r} repeated")
        fields[key] = value
        i += 1
    missing = REQUIRED_KEYS - fields.keys()
    if missing:
        names = sorted(n for n, k in FIELDS.items() if k in missing)
        raise SeedFormatError(f"{where}: missing fields {names}")
    return fields, i


def parse_seed_document(text: str) -> tuple[Seed, ...]:
    lines = text.splitlines()
    seeds: list[Seed] = []
    section = ""
    template_tables = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            section = line
        if LOOKS_LIKE_SEED_HEADING.match(line):
            heading = SEED_HEADING.match(line)
            if heading is None:
                raise SeedFormatError(f"line {i + 1}: malformed seed heading {line!r}")
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            where = f"seed {heading.group(1)} (line {i + 1})"
            if j >= len(lines):
                raise SeedFormatError(f"{where}: heading without a table")
            fields, i = _read_table(lines, j, where)
            seed = _seed_from_fields(fields)
            if seed.seed_id != heading.group(1):
                raise SeedFormatError(f"{where}: table ID {seed.seed_id} differs from heading")
            seeds.append(seed)
            continue
        if line == TABLE_HEADER:
            if section != TEMPLATE_SECTION or template_tables:
                raise SeedFormatError(f"line {i + 1}: a seed table without a '### Sxx:' heading")
            template_tables += 1
        i += 1
    return tuple(seeds)


def load_seeds(path: Path = SEED_DOC) -> tuple[Seed, ...]:
    return parse_seed_document(path.read_text(encoding="utf-8"))


# --- Label checks (CI runs these; the runner refuses a dataset that fails them) ------------


def label_problems(seeds: Iterable[Seed]) -> list[str]:
    seeds = list(seeds)
    problems: list[str] = []
    ids = [s.seed_id for s in seeds]
    if len(seeds) != EXPECTED_SEED_COUNT:
        problems.append(f"expected {EXPECTED_SEED_COUNT} seeds, found {len(seeds)}")
    repeated = sorted(i for i, n in Counter(ids).items() if n > 1)
    if repeated:
        problems.append(f"repeated seed ids {repeated}")
    by_id = {s.seed_id: s for s in seeds}
    everything = frozenset(Typology)
    for s in seeds:
        parts = (s.required_typologies, s.acceptable_typologies, s.forbidden_typologies)
        if any(
            a & b for a, b in ((parts[0], parts[1]), (parts[0], parts[2]), (parts[1], parts[2]))
        ):
            problems.append(f"{s.seed_id}: typology sets overlap")
        if frozenset().union(*parts) != everything:
            problems.append(f"{s.seed_id}: typology sets do not cover every typology")
        if not s.allowed_risk_levels:
            problems.append(f"{s.seed_id}: no allowed risk level")
        for other in s.related:
            if other not in by_id:
                problems.append(f"{s.seed_id}: references unknown seed {other}")
        if s.relation is Relation.TWIN:
            twin = by_id.get(s.related[0])
            if twin is not None and (twin.relation, twin.related) != (
                Relation.TWIN_OF,
                (s.seed_id,),
            ):
                problems.append(f"{s.seed_id}: twin {twin.seed_id} does not name it back")
        if s.relation is Relation.TWIN_OF:
            base = by_id.get(s.related[0])
            if base is not None and (base.relation, base.related) != (Relation.TWIN, (s.seed_id,)):
                problems.append(f"{s.seed_id}: {base.seed_id} does not name it as its twin")
        if s.typology is None and s.required_typologies:
            problems.append(f"{s.seed_id}: typology none but typologies are required")
        if s.typology is not None and s.typology not in s.required_typologies:
            problems.append(f"{s.seed_id}: its own typology is not required")
    return problems
