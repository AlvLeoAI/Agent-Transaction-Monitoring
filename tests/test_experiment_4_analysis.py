"""``evals/analysis/experiment_4.py``: Experiment 4's hypotheses, selection bars and selection.

Offline. Experiment 3's committed ``v4`` run must reproduce every reference value the section
quotes, and the section must still say what the script transcribes from it. The three-run
flow is exercised on copies of that run relabelled as A, B and C, and the three committed
Experiment 4 runs must give the tables and verdicts the section's Results record.
"""

import json
import shutil
from collections.abc import Callable
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from agent_transaction_monitoring.prompts import load_classifier_prompt
from agent_transaction_monitoring.settings import DEFAULT_PROMPTS_DIR, MODEL_PRICING
from evals.analysis import experiment_3 as e3
from evals.analysis import experiment_4 as e4
from evals.analysis.experiment_3 import Verdict
from evals.graders import CostSummary, Ratio
from evals.records import CONFIG_FILENAME
from evals.seeds import load_seeds

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "eval" / "experiment-hypotheses.md"
EXPERIMENT_3_V4 = ROOT / "evals" / "runs" / "20261225T163105Z-v4-dev"
SEED_IDS = sorted(s.seed_id for s in load_seeds())
A, B, C = e4.CONFIGURATIONS

# The lines of the section that the script's configurations, bars, reference values,
# counting rule and selection rule transcribe, word for word.
SECTION_LINES = [
    "| **A** (control) | `claude-haiku-5-5` | `low` | |",
    "| **B** | `claude-haiku-5-5` | `medium` | effort (B against A) |",
    "| **C** | `claude-sonnet-5-6` | `medium` | model (C against B) |",
    "- **Held constant:** prompt `v4` (SHA-256 "
    "`9d1fef44a741647a609ae5677950ef8b79e3dde5c9f726f541a39063e76ac064`), thinking "
    "`adaptive`, `max_tokens` `4096`, `dev` split (`120` variants), `runs = 3` (`360` "
    "calls per configuration), `dataset_sha256` "
    "`8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a`, the current "
    "seed labels, and the same dependency versions in all three runs, recorded in each "
    "`config.json`.",
    "- **Metrics:** as computed by `evals/report.py`, plus the thinking tokens the API "
    "reports for each response (`usage.output_tokens_details.thinking_tokens`). An "
    "output counts as **thought first** when it reports at least `50` thinking tokens. "
    "The bar is above zero because the count includes the block's delimiter tokens.",
    "- Each seed has 24 outputs per configuration. Only valid outputs are counted.",
    "- A seed with fewer than 22 valid outputs in a configuration is **not evaluable** "
    "there, and that configuration cannot be selected.",
    "- A hypothesis is supported only if every one of its bars is met. It is refuted if "
    "any refutation bar is met. Anything else is inconclusive.",
    "Reference values are Experiment 3's `v4` run.",
    "- **H4.1 (effort makes the model think first):** Supported if the share of valid "
    "outputs that thought first is **at least `60%`** in B and **at least `20` "
    "percentage points** above A. Refuted if B is less than `10` points above A. Not "
    "evaluable if the API does not report the count.",
    "- **H4.2 (thinking first removes the contradictions):** Supported if B names "
    "`structuring` on **at most `3`** valid `S09` outputs (reference: `11/23`) and has "
    "**at most `2`** false positives on `S03-T` (reference: `6/24`). Refuted if "
    "`structuring` appears on `9` or more `S09` outputs.",
    "- **H4.3 (effort restores `S04`'s risk):** Supported if B rates `S04` below `high` "
    "on **at most `2`** valid outputs (reference: `11/24`). Refuted if it does so on `8` "
    "or more. If it is refuted, the cause is more likely the wording of the `risk_level` "
    "definitions than missing thinking.",
    "- **H4.4 (Sonnet meets every bar):** Supported if C meets every selection bar "
    "below. Refuted if it misses any.",
    "They are Experiment 3's supporting bars, unchanged.",
    "| Names `misdirection` | `S06` | at most `3` | `0/24` |",
    "| Omits `other` | `S06` | at most `4` | `0/24` |",
    "| Names `layering` | `S05`, `S10` | at least half of the valid outputs of each | "
    "`18/24`, `20/23` |",
    "| False positives | `S02-T`, `S05-T` | at most `6` each | `0/24`, `6/24` |",
    "| Names `structuring` | `S09` | at most `3` | `11/23` |",
    "| Required typology missing | `S01`, `S02`, `S03`, `S04`, `S07`, `S09` | at most "
    "`2` per seed | `0` in each |",
    "| Risk below `high` | `S04` | at most `2` | `11/24` |",
    "| `S08 risk inflation` | `S08` | `0` | `0/24` |",
    "| False positives | `S03-T` | at most `2` | `6/24` |",
    "| Invalid outputs | all | at most `6/360` | `2/360` |",
    "- The selected configuration is the cheapest one, by mean cost per assessment, that "
    "meets every selection bar.",
    "- If none does, there is no selection. The misses are reported as measured, and the "
    "owner decides what `v5` builds on and records why.",
    "- Selection only decides which configuration `v5` builds on. It does not change the "
    "production default, which waits for a final configuration confirmed on `holdout`.",
    "- **`max_tokens` is `4096` here and was `2048` in Experiment 3**, because thinking "
    "counts toward it. All three configurations use the new value.",
    "- **Experiment 3 has no exact reference for H4.1.** It did not record thinking "
    "tokens; the estimate from text length was `134/358` for `v4`. A provides the "
    "reference.",
    "- **Control check.** If A differs from Experiment 3's `v4` run by more than `6` "
    "outputs on any reference value, that is reported before any verdict.",
    "- **Out of scope.** The `risk_level` definitions are unchanged. `S03` (`13/24` "
    "`high`) and `S06` (`12/24` `high`) are reported for each configuration but are not "
    "selection bars. They are `v5`'s target.",
    "- **Reported, not a bar:** cost per assessment on alerted variants, projected to "
    "the scenario's 6,000 calls a month.",
]


@pytest.fixture(scope="module")
def experiment_3_v4() -> e3.Run:
    return e3.load_run(EXPERIMENT_3_V4, "v4")


def experiment_4_section() -> list[str]:
    doc = DOC.read_text(encoding="utf-8")
    return doc[doc.index("\n## Experiment 4:") + 1 :].split("\n## ", 1)[0].split("\n")


# --- Reference values ---------------------------------------------------------------------


def test_experiment_3s_v4_run_reproduces_every_reference_value_in_the_section(
    experiment_3_v4: e3.Run,
) -> None:
    counts = e4.reference_counts(experiment_3_v4)
    references = {
        **e4.REFERENCE,
        **e4.NOTE_REFERENCE,
        e4.THINKING_ESTIMATE_KEY: e4.THINKING_ESTIMATE_REFERENCE,
    }
    assert set(counts) == set(references), "a quoted value is not counted, or the reverse"
    for key, reference in references.items():
        assert counts[key].k == reference.count, key
        if reference.of is not None:
            assert counts[key].n == reference.of, key


def test_the_reference_values_are_the_ones_the_section_quotes() -> None:
    def text(mapping: object) -> dict[str, str]:
        assert isinstance(mapping, dict)
        return {key: str(reference) for key, reference in mapping.items()}

    assert text(dict(e4.REFERENCE)) == {
        "S06.misdirection": "0/24",
        "S06.other_omitted": "0/24",
        "S05.layering": "18/24",
        "S10.layering": "20/23",
        "S02-T.false_positives": "0/24",
        "S05-T.false_positives": "6/24",
        "S09.structuring": "11/23",
        "S01.required_missing": "0",
        "S02.required_missing": "0",
        "S03.required_missing": "0",
        "S04.required_missing": "0",
        "S07.required_missing": "0",
        "S09.required_missing": "0",
        "S04.risk_not_high": "11/24",
        "S08.risk_inflation": "0/24",
        "S03-T.false_positives": "6/24",
        "all.invalid_outputs": "2/360",
    }
    assert text(dict(e4.NOTE_REFERENCE)) == {"S03.risk_high": "13/24", "S06.risk_high": "12/24"}
    assert str(e4.THINKING_ESTIMATE_REFERENCE) == "134/358"


def test_every_bar_has_a_reference_value() -> None:
    bars = [*e4.SELECTION_BARS, *(b for h in e4.HYPOTHESES for b in (*h.support, *h.refute))]
    assert {b.measure for b in bars} == set(e4.REFERENCE)


@pytest.mark.parametrize("line", SECTION_LINES, ids=lambda line: line[:40])
def test_the_section_still_says_what_the_script_transcribes(line: str) -> None:
    assert line in experiment_4_section()


def test_the_configurations_and_held_constant_settings_are_the_sections() -> None:
    assert [(c.name, c.model, c.effort, c.role) for c in e4.CONFIGURATIONS] == [
        ("A", "claude-haiku-5-5", "low", "control"),
        ("B", "claude-haiku-5-5", "medium", "effort (B against A)"),
        ("C", "claude-sonnet-5-6", "medium", "model (C against B)"),
    ]
    assert dict(e4.HELD_CONSTANT) == {
        "prompt_version": "v4",
        "prompt_sha256": "9d1fef44a741647a609ae5677950ef8b79e3dde5c9f726f541a39063e76ac064",
        "max_tokens": 4096,
        "runs": 3,
        "split": "dev",
        "variant_count": 120,
        "dataset_sha256": "8c91712727b55b707825184551f19b40340bab164cae8edf341a241df528699a",
    }
    assert e4.THINKING == "adaptive"
    assert (e4.MIN_VALID, e4.CONTROL_TOLERANCE) == (22, 6) == (e3.MIN_VALID, e3.CONTROL_TOLERANCE)
    assert e4.THOUGHT_FIRST_MIN_TOKENS == 50
    assert (e4.H41_MIN_SHARE, e4.H41_MIN_LEAD, e4.H41_REFUTING_LEAD) == (60, 20, 10)
    assert e4.SCENARIO_CALLS_PER_MONTH == 6_000 == 200 * 30
    assert f"- {e4.SELECTION_SCOPE}" in experiment_4_section()


def test_the_prompt_and_models_exist_as_the_section_names_them() -> None:
    assert load_classifier_prompt(DEFAULT_PROMPTS_DIR, "v4").sha256 == e4.PROMPT_SHA256
    assert e4.DATASET_SHA256 == e3.DATASET_SHA256
    for c in e4.CONFIGURATIONS:
        assert c.model in MODEL_PRICING, c.name


def test_the_selection_bars_are_experiment_3s_supporting_bars_as_the_section_lists_them() -> None:
    assert tuple(b for h in e3.HYPOTHESES for b in h.support) == e4.SELECTION_BARS
    assert [(b.measure, b.text) for b in e4.SELECTION_BARS] == [
        ("S06.misdirection", "at most 3"),
        ("S06.other_omitted", "at most 4"),
        ("S05.layering", "at least half of the valid outputs"),
        ("S10.layering", "at least half of the valid outputs"),
        ("S02-T.false_positives", "at most 6"),
        ("S05-T.false_positives", "at most 6"),
        ("S09.structuring", "at most 3"),
        ("S01.required_missing", "at most 2 misses"),
        ("S02.required_missing", "at most 2 misses"),
        ("S03.required_missing", "at most 2 misses"),
        ("S04.required_missing", "at most 2 misses"),
        ("S07.required_missing", "at most 2 misses"),
        ("S09.required_missing", "at most 2 misses"),
        ("S04.risk_not_high", "at most 2 misses"),
        ("S08.risk_inflation", "0"),
        ("S03-T.false_positives", "at most 2"),
        ("all.invalid_outputs", "at most 6"),
    ]


# --- H4.1: thinking tokens ----------------------------------------------------------------

S, R, I = Verdict.SUPPORTED, Verdict.REFUTED, Verdict.INCONCLUSIVE  # noqa: E741
N = Verdict.NOT_EVALUABLE


def think(first: int, valid: int, *, reported: int | None = None) -> e4.Thinking:
    """``first`` of ``valid`` outputs at the bar (50 tokens), the rest one token below it."""
    tokens = [50] * first + [49] * (valid - first)
    return e4.Thinking(valid, tuple(sorted(tokens[: valid if reported is None else reported])), 0)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ((0, 100), (60, 100), S),
        ((40, 100), (60, 100), S),  # exactly 60% and exactly 20 points
        ((41, 100), (60, 100), I),  # 19 points
        ((30, 100), (59, 100), I),  # 29 points, but below 60%
        ((50, 100), (60, 100), I),  # exactly 10 points is not "less than 10"
        ((51, 100), (60, 100), R),  # 9 points
        ((0, 100), (9, 100), R),
        ((80, 100), (70, 100), R),  # B below A
        ((143, 358), (215, 358), S),  # 39.9% and 60.1%: 20.1 points
        ((144, 358), (215, 358), I),  # 19.8 points
        ((100, 357), (215, 358), S),  # different numbers of valid outputs
        ((1, 3), (8, 15), I),  # exactly 20 points, B at 53.3%
        ((179, 358), (215, 357), I),  # 50.0% and 60.2%: 10.2 points
    ],
)
def test_h41_at_the_sections_bars(
    a: tuple[int, int], b: tuple[int, int], expected: Verdict
) -> None:
    result, why = e4.h41(think(*a), think(*b))
    assert result is expected, why


def test_h41_compares_percentage_points_exactly() -> None:
    assert e4.lead(Ratio(143, 358), Ratio(215, 358)) == Fraction(7200, 358)
    assert e4.lead(Ratio(1, 3), Ratio(8, 15)) == 20
    # 19.97 points reads as "+20.0" to one decimal, and is still below the bar.
    a, b = think(2003, 10000), think(4000, 10000)
    assert e4._points(e4.lead(a.share, b.share)) == "+20.0"
    assert e4.h41(a, think(6000, 10000))[0] is S
    assert e4.h41(think(4003, 10000), think(6000, 10000))[0] is I
    assert e4._points(Fraction(-67, 10)) == "-6.7"


def test_thought_first_starts_at_fifty_thinking_tokens() -> None:
    t = e4.Thinking(4, (0, 49, 50, 900), 3)
    assert (t.thought_first, t.reported, t.evaluable) == (2, 4, True)
    assert t.share == Ratio(2, 4)


@pytest.mark.parametrize(
    ("a", "b", "why"),
    [
        (think(10, 100, reported=99), think(90, 100), "A: the API reported no thinking token"),
        (think(10, 100), think(90, 100, reported=0), "B: the API reported no thinking token"),
        (think(0, 0), think(90, 100), "A: the API reported no thinking token count for 0 of 0"),
    ],
)
def test_h41_is_not_evaluable_when_the_api_did_not_report_the_count(
    a: e4.Thinking, b: e4.Thinking, why: str
) -> None:
    # A missing count is not read as 0: B would otherwise be "refuted" or "supported" on a
    # share nobody measured.
    result, reason = e4.h41(a, b)
    assert result is N
    assert why in reason


def test_experiment_3s_v4_run_has_no_exact_count(experiment_3_v4: e3.Run) -> None:
    t = e4.thinking(experiment_3_v4)
    assert (t.valid, t.reported, t.with_block, t.evaluable) == (358, 0, None, False)
    assert e4.h41(t, t)[0] is N


# --- H4.2 to H4.4 -------------------------------------------------------------------------

# Every selection bar comfortably met; each case below changes one or two values.
ALL_MET = {
    "S06.misdirection": Ratio(0, 24),
    "S06.other_omitted": Ratio(0, 24),
    "S05.layering": Ratio(24, 24),
    "S10.layering": Ratio(24, 24),
    "S02-T.false_positives": Ratio(0, 24),
    "S05-T.false_positives": Ratio(0, 24),
    "S09.structuring": Ratio(0, 24),
    **{f"{s}.required_missing": Ratio(0, 24) for s in e3.REQUIRED_SEEDS},
    "S04.risk_not_high": Ratio(0, 24),
    "S08.risk_inflation": Ratio(0, 24),
    "S03-T.false_positives": Ratio(0, 24),
    "all.invalid_outputs": Ratio(0, 360),
}
ALL_VALID = dict.fromkeys(SEED_IDS, Ratio(24, 24))
HYPOTHESIS = {h.name: h for h in e4.HYPOTHESES}


@pytest.mark.parametrize(
    ("name", "changed", "expected"),
    [
        ("H4.2", {}, S),
        ("H4.2", {"S09.structuring": Ratio(3, 24), "S03-T.false_positives": Ratio(2, 24)}, S),
        ("H4.2", {"S09.structuring": Ratio(4, 24)}, I),
        ("H4.2", {"S03-T.false_positives": Ratio(3, 24)}, I),
        ("H4.2", {"S09.structuring": Ratio(8, 24)}, I),
        ("H4.2", {"S09.structuring": Ratio(9, 24)}, R),
        ("H4.2", {"S03-T.false_positives": Ratio(24, 24)}, I),  # no refutation bar on S03-T
        ("H4.3", {}, S),
        ("H4.3", {"S04.risk_not_high": Ratio(2, 24)}, S),
        ("H4.3", {"S04.risk_not_high": Ratio(3, 24)}, I),
        ("H4.3", {"S04.risk_not_high": Ratio(7, 24)}, I),
        ("H4.3", {"S04.risk_not_high": Ratio(8, 24)}, R),
        ("H4.4", {}, S),
        ("H4.4", {"S06.misdirection": Ratio(3, 24), "S06.other_omitted": Ratio(4, 24)}, S),
        ("H4.4", {"S06.misdirection": Ratio(4, 24)}, R),
        ("H4.4", {"S10.layering": Ratio(12, 24)}, S),
        ("H4.4", {"S10.layering": Ratio(11, 24)}, R),
        ("H4.4", {"S05-T.false_positives": Ratio(7, 24)}, R),
        ("H4.4", {"S09.structuring": Ratio(4, 24)}, R),
        ("H4.4", {"S07.required_missing": Ratio(3, 24)}, R),
        ("H4.4", {"S04.risk_not_high": Ratio(3, 24)}, R),
        ("H4.4", {"S08.risk_inflation": Ratio(1, 24)}, R),
        ("H4.4", {"S03-T.false_positives": Ratio(3, 24)}, R),
        ("H4.4", {"all.invalid_outputs": Ratio(6, 360)}, S),
        ("H4.4", {"all.invalid_outputs": Ratio(7, 360)}, R),
    ],
)
def test_verdicts_at_the_sections_bars(
    name: str, changed: dict[str, Ratio], expected: Verdict
) -> None:
    result, _why = e4.verdict(HYPOTHESIS[name], {**ALL_MET, **changed}, ALL_VALID)
    assert result is expected


def test_the_reference_values_themselves_refute_h42_h43_and_h44(experiment_3_v4: e3.Run) -> None:
    # Experiment 3's `v4` answers, unchanged, miss the bars Experiment 4 is about.
    counts = e3.measure(experiment_3_v4.grades)
    valid = e3.valid_per_seed(experiment_3_v4.grades, SEED_IDS)
    assert {h.name: e4.verdict(h, counts, valid)[0] for h in e4.HYPOTHESES} == {
        "H4.2": R,
        "H4.3": R,
        "H4.4": R,
    }
    missed = e4.candidate(A, counts, valid, CostSummary(360, 214106, 594.7, 900)).missed
    assert [b.measure for b in missed] == [
        "S09.structuring",
        "S04.risk_not_high",
        "S03-T.false_positives",
    ]


@pytest.mark.parametrize(
    ("name", "seed", "valid", "changed", "expected"),
    [
        # At 22 valid outputs the seed is evaluable and the refutation bar decides.
        ("H4.2", "S09", 22, {"S09.structuring": Ratio(9, 22)}, R),
        # Below 22 its bars are not judged, even one that would refute.
        ("H4.2", "S09", 21, {"S09.structuring": Ratio(15, 21)}, I),
        ("H4.2", "S03-T", 21, {}, I),
        ("H4.3", "S04", 21, {"S04.risk_not_high": Ratio(20, 21)}, I),
        ("H4.4", "S06", 21, {}, I),
        # A bar missed on an evaluable seed still refutes H4.4.
        ("H4.4", "S06", 21, {"S09.structuring": Ratio(4, 24)}, R),
        # No selection bar names S01-T, so the hypothesis does not depend on it.
        ("H4.4", "S01-T", 0, {}, S),
    ],
)
def test_a_bar_on_a_seed_below_22_valid_outputs_is_not_judged(
    name: str, seed: str, valid: int, changed: dict[str, Ratio], expected: Verdict
) -> None:
    result, why = e4.verdict(
        HYPOTHESIS[name], {**ALL_MET, **changed}, {**ALL_VALID, seed: Ratio(valid, 24)}
    )
    assert result is expected
    if expected is I:
        configuration = HYPOTHESIS[name].configuration
        assert f"not evaluable in {configuration}: `{seed}` has {valid} valid outputs" in why


def test_each_hypothesis_is_about_one_configuration() -> None:
    assert {h.name: h.configuration for h in e4.HYPOTHESES} == {
        "H4.2": "B",
        "H4.3": "B",
        "H4.4": "C",
    }
    assert HYPOTHESIS["H4.4"].a_missed_bar_refutes
    assert not HYPOTHESIS["H4.2"].a_missed_bar_refutes
    assert not HYPOTHESIS["H4.3"].a_missed_bar_refutes


# --- Selection ----------------------------------------------------------------------------


def cost(total: int, records: int = 360) -> CostSummary:
    return CostSummary(records, total, total / records, 0)


def candidates(
    totals: tuple[int, int, int],
    *,
    counts: dict[str, dict[str, Ratio]] | None = None,
    valid: dict[str, dict[str, Ratio]] | None = None,
) -> list[e4.Candidate]:
    return [
        e4.candidate(
            c,
            {**ALL_MET, **(counts or {}).get(c.name, {})},
            {**ALL_VALID, **(valid or {}).get(c.name, {})},
            cost(total),
        )
        for c, total in zip(e4.CONFIGURATIONS, totals, strict=True)
    ]


def selected(found: list[e4.Candidate]) -> str | None:
    chosen = e4.select(found)
    return None if chosen is None else chosen.configuration.name


def test_the_cheapest_configuration_that_meets_every_bar_is_selected() -> None:
    assert selected(candidates((200_000, 300_000, 4_000_000))) == "A"
    assert selected(candidates((300_000, 200_000, 4_000_000))) == "B"
    assert selected(candidates((300_000, 200_000, 100_000))) == "C"
    found = candidates((200_000, 300_000, 4_000_000))
    assert e4.selection_summary(found) == (
        "Selected: A (`claude-haiku-5-5`, effort `low`), the cheapest by mean cost per "
        "assessment of the configurations that meet every selection bar (A, B, C)."
    )


def test_a_cheaper_configuration_that_misses_a_bar_is_not_selected() -> None:
    missing = {"S04.risk_not_high": Ratio(3, 24)}
    found = candidates((200_000, 300_000, 4_000_000), counts={"A": missing})
    assert selected(found) == "B"
    assert [c.eligible for c in found] == [False, True, True]
    found = candidates((200_000, 300_000, 4_000_000), counts={"A": missing, "B": missing})
    assert selected(found) == "C"
    assert "that meet every selection bar (C)" in e4.selection_summary(found)


def test_a_configuration_with_a_seed_that_is_not_evaluable_cannot_be_selected() -> None:
    # S01-T is named by no selection bar, and still bars the configuration.
    found = candidates((200_000, 300_000, 4_000_000), valid={"A": {"S01-T": Ratio(21, 24)}})
    assert found[0].short == ("S01-T",)
    assert found[0].missed == ()
    assert not found[0].eligible
    assert selected(found) == "B"
    # At 22 valid outputs it is evaluable.
    found = candidates((200_000, 300_000, 4_000_000), valid={"A": {"S01-T": Ratio(22, 24)}})
    assert selected(found) == "A"


def test_no_configuration_meeting_every_bar_means_no_selection() -> None:
    missing = {"all.invalid_outputs": Ratio(7, 360)}
    found = candidates((1, 2, 3), counts=dict.fromkeys("ABC", missing))
    assert e4.select(found) is None
    assert e4.selection_summary(found).startswith("No selection: no configuration meets every")


def test_mean_cost_is_compared_exactly_and_a_tie_goes_to_the_earlier_configuration() -> None:
    # 214,106 and 214,107 micro-USD over 360 records both read "594.7".
    found = candidates((214_107, 214_106, 4_000_000))
    assert f"{found[0].cost.mean_micro_usd:.1f}" == f"{found[1].cost.mean_micro_usd:.1f}"
    assert selected(found) == "B"
    assert found[1].mean_cost == Fraction(214_106, 360)
    tied = candidates((214_106, 214_106, 4_000_000))
    assert selected(tied) == "A"
    assert e4.selection_summary(tied).endswith(
        "Same mean cost as B: the earlier configuration is taken."
    )


# --- Control check ------------------------------------------------------------------------


def test_experiment_3s_v4_run_passes_the_control_check(experiment_3_v4: e3.Run) -> None:
    counts = e3.measure(experiment_3_v4.grades)
    rows = e4.control_check(counts, e3.valid_per_seed(experiment_3_v4.grades, SEED_IDS))
    assert [r.key for r in rows] == [*e4.REFERENCE, *e4.NOTE_REFERENCE]
    assert {r.difference for r in rows} == {0}
    assert not any(r.flagged for r in rows)
    assert e4.control_summary(rows) == (
        "Control check: no reference value differs by more than 6 outputs."
    )


@pytest.mark.parametrize(
    ("key", "measured", "flagged"),
    [
        ("S09.structuring", 17, False),  # reference 11
        ("S09.structuring", 18, True),
        ("S09.structuring", 5, False),
        ("S09.structuring", 4, True),
        ("S04.risk_not_high", 4, True),  # reference 11
        ("S03.risk_high", 19, False),  # reference 13, quoted in the declared notes
        ("S03.risk_high", 20, True),
        ("S06.risk_high", 5, True),  # reference 12
    ],
)
def test_the_control_check_flags_more_than_six_outputs_either_way(
    experiment_3_v4: e3.Run, key: str, measured: int, flagged: bool
) -> None:
    counts = {**e3.measure(experiment_3_v4.grades), key: Ratio(measured, 24)}
    rows = e4.control_check(counts, ALL_VALID)
    assert [r.key for r in rows if r.flagged] == ([key] if flagged else [])
    assert ("1 reference value(s) differ by more than 6" in e4.control_summary(rows)) == flagged


def test_the_control_check_does_not_judge_a_seed_below_22_valid_outputs(
    experiment_3_v4: e3.Run,
) -> None:
    counts = {**e3.measure(experiment_3_v4.grades), "S09.structuring": Ratio(0, 21)}
    rows = e4.control_check(counts, {**ALL_VALID, "S09": Ratio(21, 24)})
    row = {r.key: r for r in rows}["S09.structuring"]
    assert not row.evaluable
    assert not row.flagged
    assert "Not evaluable in A: `S09` names `structuring`" in e4.control_summary(rows)


# --- Cost on alerted variants -------------------------------------------------------------


def test_cost_on_alerted_variants_is_projected_to_the_scenarios_calls(
    experiment_3_v4: e3.Run,
) -> None:
    alerted = e4.alerted_cost(experiment_3_v4)
    # The six seeds where a rule fires, 24 records each.
    assert alerted == e4.AlertedCost(144, 83_354)
    assert {r.seed_id for r in experiment_3_v4.records if r.assessment.alert_ids} == {
        "S01", "S02", "S03", "S04", "S05", "S06"
    }  # fmt: skip
    # 83,354 / 144 * 6,000 = 3,473,083.3 micro-USD a month.
    assert alerted.projected_micro_usd == 3_473_083
    assert e4._usd(3_473_083) == "3.47 USD"
    assert e4.AlertedCost(0, 0).projected_micro_usd is None
    assert e4.AlertedCost(3, 1).projected_micro_usd == 2_000
    assert e4.AlertedCost(4, 1).projected_micro_usd == 1_500
    assert e4._usd(1_995_000) == "2.00 USD"


# --- The committed Experiment 4 runs ------------------------------------------------------

EXPERIMENT_4_RUNS = tuple(
    ROOT / "evals" / "runs" / name
    for name in ("20261226T040120Z-v4-dev", "20261226T041526Z-v4-dev", "20261226T043830Z-v4-dev")
)


@pytest.fixture(scope="module")
def experiment_4() -> e4.Analysis:
    a_dir, b_dir, c_dir = EXPERIMENT_4_RUNS
    return e4.analyse(a_dir, b_dir, c_dir)


def test_the_results_quote_the_scripts_tables_for_the_committed_runs(
    experiment_4: e4.Analysis,
) -> None:
    section = "\n".join(experiment_4_section())
    results = section[section.index("\n### Results\n") :]
    rows = e4.control_check(experiment_4.counts[e4.CONTROL], experiment_4.valid[e4.CONTROL])
    candidates = experiment_4.candidates()
    tables = {
        "runs": e4.runs_table(experiment_4),
        "valid outputs": e4.valid_table(experiment_4),
        "control check": e4.control_table(rows),
        "control summary": e4.control_summary(rows),
        "thinking tokens": e4.thinking_table(experiment_4),
        "H4.1": e4.thinking_summary(experiment_4),
        "bars of H4.2 and H4.3": e4.bars_table(experiment_4),
        "selection bars": e4.selection_bars_table(experiment_4),
        "verdicts": e4.verdicts_table(experiment_4),
        "selection": e4.selection_table(candidates),
        "selection summary": e4.selection_summary(candidates),
        "selection scope": e4.SELECTION_SCOPE,
        "declared notes": e4.notes_table(experiment_4),
        "cost on alerted variants": e4.alerted_cost_table(experiment_4),
        "false positives": e4.false_positive_table(experiment_4),
        "answers": e4.answers_table(experiment_4),
        "not valid": e4.not_valid_table(experiment_4),
    }
    for name, table in tables.items():
        assert table in results, name
    # The control check is recorded before any verdict, and every subsection is marked.
    order = [
        results.index(tables[name])
        for name in ("runs", "control check", "H4.1", "selection bars", "verdicts", "selection")
    ]
    assert order == sorted(order)
    headings = [line for line in results.split("\n") if line.startswith("#### ")]
    assert headings
    assert all(line.endswith("(not yet audited)") for line in headings)


def test_the_results_name_the_three_run_directories_in_the_scripts_command(
    experiment_4: e4.Analysis,
) -> None:
    section = "\n".join(experiment_4_section())
    command = "uv run python -m evals.analysis.experiment_4 " + " ".join(
        f"evals/runs/{path.name}" for path in EXPERIMENT_4_RUNS
    )
    assert f"`{command}`" in section
    assert "- **Status:** Run on 2026-12-26. Results not yet audited." in section.split("\n")
    assert [experiment_4.runs[name].directory for name in e4.NAMES] == list(EXPERIMENT_4_RUNS)


def test_the_committed_runs_give_the_recorded_verdicts(experiment_4: e4.Analysis) -> None:
    verdicts = {name: result for name, _title, result, _why in experiment_4.verdicts()}
    assert verdicts == {"H4.1": S, "H4.2": S, "H4.3": S, "H4.4": R}
    # The three runs are complete, cite experiment 4 and recorded the same installed versions.
    assert e4.run_notes(experiment_4) == []
    rows = e4.control_check(experiment_4.counts[e4.CONTROL], experiment_4.valid[e4.CONTROL])
    assert len(rows) == 19
    assert not any(row.flagged for row in rows)
    assert all(row.evaluable for row in rows)
    # Every seed is evaluable in every configuration, and the API reported every count.
    assert all(e4.not_evaluable(experiment_4.valid[name]) == () for name in e4.NAMES)
    assert all(experiment_4.thinking[name].evaluable for name in e4.NAMES)
    # No configuration meets every selection bar, so none is selected.
    candidates = experiment_4.candidates()
    assert [[b.measure for b in c.missed] for c in candidates] == [
        ["S09.structuring", "S04.risk_not_high", "S03-T.false_positives"],
        ["S09.required_missing"],
        ["S09.required_missing"],
    ]
    assert e4.select(candidates) is None
    assert e4.selection_summary(candidates).startswith("No selection:")


# --- Run directories ----------------------------------------------------------------------

Tokens = Callable[[int], int | None]


def as_configuration(
    target: Path, configuration: e4.Configuration, tokens: Tokens | None = None
) -> Path:
    """Experiment 3's ``v4`` run relabelled as an Experiment 4 run of ``configuration``.

    The answers are Experiment 3's. ``tokens`` gives each record's thinking token count from
    its position in the file; None leaves the field out, as in the original run.
    """
    shutil.copytree(EXPERIMENT_3_V4, target)
    config = json.loads((target / CONFIG_FILENAME).read_text(encoding="utf-8"))
    config["config"].update(model=configuration.model, effort=configuration.effort)
    config["config"].update(max_tokens=4096)
    config["config"]["hypotheses"]["experiment"] = "4"
    (target / CONFIG_FILENAME).write_text(json.dumps(config), encoding="utf-8")
    for path in sorted(target.glob("run-*.jsonl")):
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for position, record in enumerate(records):
            assessment = record["assessment"]
            assessment["requested_model"] = configuration.model
            assessment["request_parameters"].update(effort=configuration.effort, max_tokens=4096)
            if tokens is not None:
                assessment["thinking_tokens"] = tokens(position)
                assessment["thinking_block_count"] = 1 if tokens(position) else 0
        path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return target


def every_third_skips(count: int) -> Tokens:
    """``count`` thinking tokens, except none on every third record."""
    return lambda position: count if position % 3 else 0


@pytest.fixture(scope="module")
def three_runs(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path, Path]:
    base = tmp_path_factory.mktemp("experiment-4")
    return (
        as_configuration(base / "a", A, lambda _position: 49),
        as_configuration(base / "b", B, every_third_skips(50)),
        as_configuration(base / "c", C, every_third_skips(900)),
    )


def edit_config(run: Path, change: Callable[[dict[str, Any]], None]) -> None:
    config = json.loads((run / CONFIG_FILENAME).read_text(encoding="utf-8"))
    change(config)
    (run / CONFIG_FILENAME).write_text(json.dumps(config), encoding="utf-8")


def test_the_three_runs_are_reported_with_the_control_check_before_any_verdict(
    three_runs: tuple[Path, Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    assert e4.main([str(d) for d in three_runs]) == 0
    out = capsys.readouterr().out
    order = [
        "## Runs",
        "## Control check",
        "## Thinking tokens reported by the API",
        "## Bars of H4.2 and H4.3",
        "## Selection bars",
        "## Verdicts",
        "## Selection\n",
        "## Declared notes",
    ]
    assert [out.index(heading) for heading in order] == sorted(out.index(h) for h in order)
    assert "Control check: no reference value differs by more than 6 outputs." in out
    assert "Note:" not in out
    # Thinking tokens: 0 of 358 at 49 tokens; two in three at 50 tokens.
    assert "| A (control) | 358 | 358/358 | 0/358 | 0.0% | 358/358 | 49 / 49 / 49 |" in out
    assert "| B | 358 | 358/358 | 240/358 | 67.0% | 240/358 | 0 / 50 / 50 |" in out
    assert "| C | 358 | 358/358 | 240/358 | 67.0% | 240/358 | 0 / 900 / 900 |" in out
    same = "11/23 | 11/23 | 11/23 | 11/23"
    for row in (
        f"H4.2 | `S09` names `structuring` | supported if at most 3 | {same} | no",
        f"H4.2 | `S09` names `structuring` | refuted if 9 or more | {same} | yes",
        "H4.3 | `S04` risk is not `high` | refuted if 8 or more "
        "| 11/24 | 11/24 | 11/24 | 11/24 | yes",
        "`S09` names `structuring` | at most 3 | 11/23 "
        "| 11/23, missed | 11/23, missed | 11/23, missed",
        "invalid outputs, all seeds | at most 6 | 2/360 | 2/360, met | 2/360, met | 2/360, met",
        "`S03` risk is `high` | 13/24 | 13/24 | 13/24 | 13/24",
        "A (control) | 144 | 578.8 | 3,473,083 micro-USD (3.47 USD)",
        "Model requested | `claude-haiku-5-5` | `claude-haiku-5-5` | `claude-sonnet-5-6`",
    ):
        assert f"| {row} |" in out, row
    verdicts = out[out.index("## Verdicts") : out.index("## Selection\n")]
    assert [line.split(" | ")[1] for line in verdicts.splitlines() if line.startswith("| H4.")] == [
        "supported",
        "refuted",
        "refuted",
        "refuted",
    ]
    assert (
        "| H4.1 (effort makes the model think first) | supported | every bar met: "
        "B 67.0% (240/358), A 0.0% (0/358), B +67.0 points against A |"
    ) in out
    assert "No selection: no configuration meets every selection bar" in out
    assert e4.SELECTION_SCOPE in out
    for name in ("A", "B", "C"):
        assert (
            f"| {name} | `S10.dev.05` | 2 | `schema_invalid` | `end_turn` | "
            "rationale: String should have at most 600 characters |"
        ) in out


def test_h41_is_reported_not_evaluable_when_a_run_has_no_thinking_token_count(
    three_runs: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    a_dir, _b, c_dir = three_runs
    # B as the API would leave it if it reported no count: the field is absent, not 0.
    analysis = e4.analyse(a_dir, as_configuration(tmp_path / "b", B), c_dir)
    assert analysis.thinking["B"].reported == 0
    verdicts = {name: (result, why) for name, _title, result, why in analysis.verdicts()}
    assert verdicts["H4.1"] == (
        N,
        "B: the API reported no thinking token count for 358 of 358 valid outputs",
    )
    out = e4.render(analysis)
    assert (
        "| B | 358 | 0/358 | not evaluable | not evaluable | not recorded | none reported |" in out
    )
    assert "| H4.1 (effort makes the model think first) | not evaluable |" in out
    # The other hypotheses do not depend on the count.
    assert [verdicts[name][0] for name in ("H4.2", "H4.3", "H4.4")] == [R, R, R]


def test_a_count_missing_on_one_valid_output_is_enough(
    three_runs: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    a_dir, _b, c_dir = three_runs
    # Only the first record of each of the three files lacks the count; the rest report 900.
    b_dir = as_configuration(tmp_path / "b", B, lambda position: None if position == 0 else 900)
    first = json.loads((b_dir / "run-1.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert first["assessment"]["validation_status"] == "valid"
    analysis = e4.analyse(a_dir, b_dir, c_dir)
    t = analysis.thinking["B"]
    assert (t.valid, t.reported, t.thought_first) == (358, 355, 355)
    result, why = e4.h41(analysis.thinking["A"], t)
    assert result is N
    assert why == "B: the API reported no thinking token count for 3 of 358 valid outputs"


def test_a_run_that_stopped_early_is_reported_and_cannot_be_selected(
    three_runs: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    a_dir, b_dir, _c = three_runs
    c_dir = as_configuration(tmp_path / "c", C, every_third_skips(900))
    (c_dir / "run-3.jsonl").unlink()

    def stop(config: dict[str, Any]) -> None:
        config["outcome"].update(completed_calls=240, stopped_early="cost cap: spent")

    edit_config(c_dir, stop)
    analysis = e4.analyse(a_dir, b_dir, c_dir)
    out = e4.render(analysis)
    assert "Note: C has 240 records of 360." in out
    assert "Note: C stopped early: cost cap: spent." in out
    assert "| `S06` | 24/24 | 24/24 | 16/16 (not evaluable) |" in out
    candidate = analysis.candidates()[2]
    assert candidate.short == tuple(SEED_IDS)
    assert candidate.missed == ()
    assert not candidate.eligible
    verdicts = {name: result for name, _title, result, _why in analysis.verdicts()}
    assert verdicts["H4.4"] is I


def test_runs_on_other_versions_or_hypotheses_are_noted(
    three_runs: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    a_dir, b_dir, _c = three_runs
    c_dir = as_configuration(tmp_path / "c", C, every_third_skips(900))

    def change(config: dict[str, Any]) -> None:
        config["config"]["dependencies"]["anthropic"] = "9.9.9"
        config["config"]["hypotheses"].update(commit="0" * 40, experiment="3")

    edit_config(c_dir, change)
    notes = e4.run_notes(e4.analyse(a_dir, b_dir, c_dir))
    assert notes == [
        "C does not cite experiment 4.",
        "The three runs did not record the same installed versions.",
        "The three runs do not cite the same hypotheses commit.",
    ]


def test_experiment_3s_own_run_is_refused_as_an_experiment_4_run(
    capsys: pytest.CaptureFixture[str],
) -> None:
    run = str(EXPERIMENT_3_V4)
    assert e4.main([run, run, run]) == 1
    assert "max_tokens is 2048, Experiment 4 holds it at 4096" in capsys.readouterr().err


def test_run_directories_in_the_wrong_order_are_refused(
    three_runs: tuple[Path, Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    a_dir, b_dir, c_dir = three_runs
    assert e4.main([str(b_dir), str(a_dir), str(c_dir)]) == 1
    assert "effort is medium, configuration A uses low" in capsys.readouterr().err
    assert e4.main([str(a_dir), str(c_dir), str(b_dir)]) == 1
    assert (
        "model is claude-sonnet-5-6, configuration B uses claude-haiku-5-5"
        in capsys.readouterr().err
    )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("dataset_sha256", "0" * 64, r"dataset_sha256 is 0000.*Experiment 4 holds it at 8c91"),
        ("prompt_version", "v2", "prompt_version is v2, Experiment 4 holds it at v4"),
        ("prompt_sha256", "0" * 64, r"prompt_sha256 is 0000.*Experiment 4 holds it at 9d1f"),
        ("runs", 2, "runs is 2, Experiment 4 holds it at 3"),
        ("split", "holdout", "split is holdout, Experiment 4 holds it at dev"),
        ("variant_count", 119, "variant_count is 119, Experiment 4 holds it at 120"),
    ],
)
def test_a_run_on_other_settings_is_refused(
    tmp_path: Path, field: str, value: object, message: str
) -> None:
    target = as_configuration(tmp_path / "a", A)
    edit_config(target, lambda config: config["config"].update({field: value}))
    with pytest.raises(ValueError, match=message):
        e4.load_run(target, A)


@pytest.mark.parametrize(
    "change",
    [
        lambda a: a.update(requested_model="claude-sonnet-5-6"),
        lambda a: a["request_parameters"].update(effort="medium"),
        lambda a: a["request_parameters"].update(max_tokens=2048),
    ],
    ids=["model", "effort", "max_tokens"],
)
def test_a_record_sent_with_other_settings_is_refused(
    tmp_path: Path, change: Callable[[dict[str, Any]], None]
) -> None:
    target = as_configuration(tmp_path / "a", A)
    path = target / "run-2.jsonl"
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    change(records[5]["assessment"])
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    with pytest.raises(ValueError, match="run 2 was not sent with configuration A's settings"):
        e4.load_run(target, A)


def test_records_made_with_another_prompt_are_refused(tmp_path: Path) -> None:
    target = as_configuration(tmp_path / "a", A)
    shutil.copy(ROOT / "evals" / "runs" / "20261225T163105Z-v2-dev" / "run-2.jsonl", target)
    with pytest.raises(ValueError, match="was not made with the run's prompt"):
        e4.load_run(target, A)


def test_main_needs_the_three_run_directories(three_runs: tuple[Path, Path, Path]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        e4.main([str(three_runs[0]), str(three_runs[1])])
    assert exit_info.value.code == 2
