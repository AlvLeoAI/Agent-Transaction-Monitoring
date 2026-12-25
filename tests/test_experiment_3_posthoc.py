"""``evals/analysis/experiment_3_posthoc.py``: Experiment 3's post-hoc observations.

Offline: the dataset comes from the committed generators, the answers from committed JSONL.
The document must quote the script's output, and the figures it states are pinned here.
"""

from pathlib import Path

import pytest

from agent_transaction_monitoring.assessment import RiskLevel
from evals.analysis import experiment_3 as e3
from evals.analysis import experiment_3_posthoc as posthoc
from evals.analysis import s04_memo
from evals.analysis.experiment_3_posthoc import ShareClaim
from evals.graders import Ratio

DOC = Path(__file__).resolve().parent.parent / "docs" / "eval" / "experiment-hypotheses.md"
HEADING = "#### Post-hoc observations (not pre-registered)"
H, M = RiskLevel.HIGH, RiskLevel.MEDIUM


@pytest.fixture(scope="module")
def p() -> posthoc.PostHoc:
    return posthoc.analyse()


def posthoc_subsection() -> str:
    doc = DOC.read_text(encoding="utf-8")
    section = doc[doc.index("\n## Experiment 3:") + 1 :].split("\n## ", 1)[0]
    assert section.count(HEADING) == 1
    return section[section.index(HEADING) :].split("\n#### ", 1)[0]


# --- The document quotes the script ---------------------------------------------------------


def test_the_subsection_quotes_the_scripts_tables_and_figures(p: posthoc.PostHoc) -> None:
    text = posthoc_subsection()
    stated = posthoc.s09_stated_shares(p)
    false_positives = posthoc.s03t_false_positives(p)
    rows = posthoc.s04_rows(p)
    quoted = {
        "S09 table": posthoc.s09_table(stated),
        "S09 summary": posthoc.s09_summary(stated),
        "S03-T table": posthoc.s03t_table(false_positives),
        "S03-T summary": posthoc.s03t_summary(p, false_positives),
        "thinking table": posthoc.thinking_table(p),
        "high table": posthoc.high_table(p),
        "S04 variants": posthoc.s04_variant_table(rows),
        "S04 memos": posthoc.s04_memo_table(rows),
        "S04 shares": posthoc.s04_share_table(rows),
        "S04 context": posthoc.s04_context_note(p),
        **{f"thinking note {i}": n for i, n in enumerate(posthoc.thinking_notes(p))},
    }
    for name, block in quoted.items():
        assert block in text, name


def test_the_subsection_says_what_it_is() -> None:
    text = posthoc_subsection()
    assert "Not pre-registered; audited (`docs/audits/phase-2.1-exp3.md`)" in text
    assert "uv run python -m evals.analysis.experiment_3_posthoc" in text
    assert "estimate" in text
    assert "confounded with the variant" in text


def test_render_holds_every_table(p: posthoc.PostHoc) -> None:
    out = posthoc.render(p)
    assert posthoc.CONTROL_RUN in out
    assert posthoc.TEST_RUN in out
    assert posthoc.s09_table(posthoc.s09_stated_shares(p)) in out
    assert posthoc.thinking_table(p) in out
    assert posthoc.s04_share_table(posthoc.s04_rows(p)) in out


# --- `S09`: the share the rationale states ----------------------------------------------------


def test_v4_s09_structuring_outputs_8_state_the_real_share_and_3_another(
    p: posthoc.PostHoc,
) -> None:
    rows = posthoc.s09_stated_shares(p)
    assert len(rows) == e3.measure(p.analysis.test.grades)["S09.structuring"].k == 11
    by_claim = {claim: [r for r in rows if r.claim is claim] for claim in ShareClaim}
    assert len(by_claim[ShareClaim.AS_IT_IS]) == 8
    assert by_claim[ShareClaim.NONE] == []
    assert {(r.variant_id, r.run): r.stated for r in by_claim[ShareClaim.ANOTHER]} == {
        ("S09.dev.01", 1): (800, 1000),
        ("S09.dev.01", 3): (60, 970),
        ("S09.dev.06", 3): (700, 1000),
    }
    # Every payment of these variants is far below the 80% of the definition.
    assert max(r.actual[1] for r in rows) == 100
    assert {r.stated for r in by_claim[ShareClaim.AS_IT_IS]} == {(70, 100)}


@pytest.mark.parametrize(
    ("rationale", "stated"),
    [
        ("each about 7 to 10% of the 500 per-transaction limit, so", (70, 100)),
        ("(about 7-10% of the 500 per-transaction limit)", (70, 100)),
        ("roughly 7 to 10 percent of the 500 per-transaction limit", (70, 100)),
        ("which is 6% to 97% of the 500.00 per-transaction limit", (60, 970)),
        ("sits at 70-100% of the 500 per-transaction limit", (700, 1000)),
        ("about 7.5% to 9.9% of the 1,500 per-transaction limit", (75, 99)),
        # A share of another limit, or no range at all, is not a stated share.
        ("is about 55% of the 2500 period limit", None),
        ("at 100% of the per-transaction limit", None),
        ("7 to 10 payments under the 500 per-transaction limit", None),
    ],
)
def test_stated_share_reads_a_range_of_the_per_transaction_limit(
    rationale: str, stated: tuple[int, int] | None
) -> None:
    assert posthoc.stated_share(rationale) == stated


@pytest.mark.parametrize(
    ("stated", "claim"),
    [
        ((70, 100), ShareClaim.AS_IT_IS),
        ((60, 108), ShareClaim.AS_IT_IS),  # within one point at each end
        ((60, 109), ShareClaim.ANOTHER),
        ((53, 98), ShareClaim.ANOTHER),
        ((700, 1000), ShareClaim.ANOTHER),
        (None, ShareClaim.NONE),
    ],
)
def test_a_stated_share_is_the_real_one_within_a_point(
    stated: tuple[int, int] | None, claim: ShareClaim
) -> None:
    row = posthoc.StatedShare("S09.dev.01", 1, payments=32, actual=(64, 98), stated=stated)
    assert row.claim is claim


@pytest.mark.parametrize(
    ("amount", "limit"), [(1, 3), (2, 3), (1, 2000), (1, 2001), (5, 5), (48_750_000, 500_000_000)]
)
def test_shares_are_rounded_as_in_the_s04_memo_analysis(amount: int, limit: int) -> None:
    tenths = posthoc.share_tenths(amount, limit)
    assert posthoc.percent(tenths) == s04_memo.share_text(amount, limit)


# --- `S03-T`: a single payment ----------------------------------------------------------------


def test_v4_s03t_false_positives_are_all_on_a_single_payment(p: posthoc.PostHoc) -> None:
    rows = posthoc.s03t_false_positives(p)
    assert len(rows) == e3.measure(p.analysis.test.grades)["S03-T.false_positives"].k == 6
    assert {r.payments for r in rows} == {1}
    assert {r.answer for r in rows} == {"`medium` + `structuring`"}
    assert {r.variant_id for r in rows} == {"S03-T.dev.05", "S03-T.dev.07"}
    assert posthoc.s03t_summary(p, rows).startswith("6 of the 6 ")


# --- Thinking (estimate) ----------------------------------------------------------------------


def test_pass_counts_with_and_without_estimated_thinking(p: posthoc.PostHoc) -> None:
    v2 = posthoc.pass_by_thinking(p.analysis.control)
    v4 = posthoc.pass_by_thinking(p.analysis.test)
    assert v2["all"] == (Ratio(32, 79), Ratio(163, 279))
    assert v4["all"] == (Ratio(115, 134), Ratio(153, 224))
    assert v4["S04"] == (Ratio(5, 5), Ratio(8, 19))
    assert v4["S02"] == (Ratio(24, 24), Ratio(0, 0))
    for counts, run in ((v2, p.analysis.control), (v4, p.analysis.test)):
        with_thinking, without = counts["all"]
        # Every valid output is in exactly one group, and the passes are the graders'.
        assert with_thinking.n + without.n == sum(g.graded for g in run.grades) == 358
        assert with_thinking.k + without.k == sum(g.passed for g in run.grades)
        for seed_id in p.analysis.seeds:
            assert sum(r.n for r in counts[seed_id]) == sum(
                g.graded for g in run.grades if g.seed_id == seed_id
            )


def test_the_thinking_estimate_is_characters_per_output_token_below_two(
    p: posthoc.PostHoc,
) -> None:
    for run in (p.analysis.control, p.analysis.test):
        for record in run.records:
            a = record.assessment
            assert a.raw_output is not None
            assert a.usage is not None
            expected = len(a.raw_output) / a.usage.output_tokens < 2
            assert posthoc.thinking_estimated(record) is expected


def test_the_estimate_splits_the_outputs_far_from_the_threshold(p: posthoc.PostHoc) -> None:
    assert posthoc.thinking_gap(p.analysis.control) == (147, 250)
    assert posthoc.thinking_gap(p.analysis.test) == (152, 246)
    assert posthoc.thinking_variants(p.analysis.control) == (22, 88, 10)
    assert posthoc.thinking_variants(p.analysis.test) == (40, 71, 9)


# --- Seeds labelled `high` --------------------------------------------------------------------


def test_s03_s04_s06_rated_high_62_of_72_under_v2_and_38_of_72_under_v4(
    p: posthoc.PostHoc,
) -> None:
    assert posthoc.high_counts(p.analysis.control)["all"] == Ratio(62, 72)
    assert posthoc.high_counts(p.analysis.test)["all"] == Ratio(38, 72)
    for seed_id in posthoc.HIGH_LABELLED_SEEDS:
        assert p.analysis.seeds[seed_id].allowed_risk_levels == frozenset({H})


# --- `S04` by memo and by amount share --------------------------------------------------------


def test_v4_s04_medium_answers_by_memo_and_by_amount_share(p: posthoc.PostHoc) -> None:
    rows = posthoc.s04_rows(p)
    assert [r.share for r in rows] == sorted(r.share for r in rows)
    assert all(r.risk_by_version["v2"] == (H, H, H) for r in rows)
    medium = {r.variant_id: r.risk_by_version["v4"].count(M) for r in rows}
    assert medium == {
        "S04.dev.07": 3,
        "S04.dev.06": 3,
        "S04.dev.05": 1,
        "S04.dev.01": 3,
        "S04.dev.03": 0,
        "S04.dev.04": 0,
        "S04.dev.00": 1,
        "S04.dev.02": 0,
    }
    assert sum(medium.values()) == e3.measure(p.analysis.test.grades)["S04.risk_not_high"].k
    by_memo = {
        memo: sum(medium[r.variant_id] for r in rows if r.memo_id == memo)
        for memo in ("wallet-migration-1", "wallet-migration-2")
    }
    assert by_memo == {"wallet-migration-1": 4, "wallet-migration-2": 7}
    assert sum(medium[r.variant_id] for r in rows[:4]) == 10
    assert sum(medium[r.variant_id] for r in rows[4:]) == 1
    assert "| lower half | 4 | 16.2% to 29.7% | 0/12 | 10/12 |" in posthoc.s04_share_table(rows)
    assert "| upper half | 4 | 34.8% to 59.5% | 0/12 | 1/12 |" in posthoc.s04_share_table(rows)


def test_v4_sends_the_user_message_v2_sends_on_every_call(p: posthoc.PostHoc) -> None:
    assert posthoc.same_user_messages(p) == Ratio(360, 360)
    assert "on 360/360 calls." in posthoc.s04_context_note(p)


# --- Inputs -----------------------------------------------------------------------------------


def test_another_dataset_than_the_runs_recorded_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(posthoc, "dataset_sha256", lambda _: "0" * 64)
    with pytest.raises(ValueError, match="another dataset"):
        posthoc.analyse()


def test_main_prints_the_tables_and_takes_no_arguments(
    p: posthoc.PostHoc, capsys: pytest.CaptureFixture[str]
) -> None:
    assert posthoc.main([]) == 0
    assert capsys.readouterr().out == posthoc.render(p)
    assert posthoc.main(["--confirm"]) == 2
    assert "no arguments" in capsys.readouterr().err
