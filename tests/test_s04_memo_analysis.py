"""``evals/analysis/s04_memo.py`` reproduces the ``S04`` figures quoted in Experiment 2's Results.

Offline: the dataset comes from the committed generators, the answers from committed JSONL.
"""

import shutil
from pathlib import Path

import pytest

from agent_transaction_monitoring.assessment import RiskLevel
from evals.analysis import s04_memo
from evals.records import CONFIG_FILENAME, RunSummary

DOC = Path(__file__).resolve().parent.parent / "docs" / "eval" / "experiment-hypotheses.md"
H, M = RiskLevel.HIGH, RiskLevel.MEDIUM


@pytest.fixture(scope="module")
def analysis() -> s04_memo.Analysis:
    return s04_memo.analyse()


def test_the_doc_quotes_the_scripts_tables(analysis: s04_memo.Analysis) -> None:
    doc = DOC.read_text(encoding="utf-8")
    assert s04_memo.variant_table(analysis) in doc
    assert s04_memo.memo_table(analysis) in doc


def test_v3_medium_answers_are_on_one_memo_but_not_on_all_its_variants(
    analysis: s04_memo.Analysis,
) -> None:
    rows = {row.variant_id: row for row in analysis.rows}
    medium = {vid for vid, row in rows.items() if M in row.risk_by_version["v3"]}
    assert medium == {"S04.dev.01", "S04.dev.03", "S04.dev.07"}
    assert {rows[vid].risk_by_version["v3"] for vid in medium} == {(M, M, M)}
    assert {rows[vid].memo_id for vid in medium} == {"wallet-migration-2"}
    assert rows["S04.dev.05"].memo_id == "wallet-migration-2"
    assert rows["S04.dev.05"].risk_by_version["v3"] == (H, H, H)
    assert all(row.risk_by_version["v2"] == (H, H, H) for row in rows.values())


def test_innocent_cause_counts(analysis: s04_memo.Analysis) -> None:
    assert s04_memo.innocent_cause_counts(analysis) == {M: (4, 9), H: (0, 15)}


@pytest.mark.parametrize(
    ("amount", "limit", "text"),
    [(1, 3, "33.3%"), (2, 3, "66.7%"), (1, 2000, "0.1%"), (1, 2001, "0.0%"), (5, 5, "100.0%")],
)
def test_share_text_rounds_half_up_without_floats(amount: int, limit: int, text: str) -> None:
    assert s04_memo.share_text(amount, limit) == text


def test_a_run_on_another_dataset_is_refused(tmp_path: Path) -> None:
    for name in s04_memo.RUNS.values():
        shutil.copytree(s04_memo.RUNS_DIR / name, tmp_path / name)
    config = tmp_path / s04_memo.RUNS["v3"] / CONFIG_FILENAME
    summary = RunSummary.model_validate_json(config.read_bytes())
    other = summary.config.model_copy(update={"dataset_sha256": "0" * 64})
    config.write_text(summary.model_copy(update={"config": other}).model_dump_json())
    with pytest.raises(ValueError, match="dataset hash differs"):
        s04_memo.analyse(tmp_path)


def test_main_takes_no_arguments(capsys: pytest.CaptureFixture[str]) -> None:
    assert s04_memo.main(["--confirm"]) == 2
    assert "no arguments" in capsys.readouterr().err
