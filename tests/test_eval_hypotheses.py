"""Citing pre-registered hypotheses: only a committed, unchanged document can be cited,
at the latest commit that touched it, and only for an experiment it has a section for.

These tests build a throwaway git repository, so they do not depend on the checkout.
"""

import os
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from evals.hypotheses import (
    DEFAULT_HYPOTHESES,
    REPO_ROOT,
    HypothesesError,
    has_experiment_section,
    resolve,
)

DOC = Path("docs/hypotheses.md")
EXPERIMENT_1 = "## Experiment 1: v1 vs v2\n\nH1\n"
EXPERIMENT_2 = "\n## Experiment 2: ablation\n\nH2.1\n"


def git(repo: Path, *args: str, date: str = "2026-12-08T14:46:51-03:00") -> str:
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
        "GIT_AUTHOR_DATE": date,
        "GIT_COMMITTER_DATE": date,
    }
    out = subprocess.run(  # noqa: S603
        ["git", "-C", str(repo), *args],  # noqa: S607
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"  # tmp_path itself stays outside the repository
    root.mkdir()
    git(root, "init", "-q")
    (root / "README.md").write_text("repo\n")
    git(root, "add", "README.md")
    git(root, "commit", "-q", "-m", "init", date="2026-12-01T10:00:00+00:00")
    return root


def write(repo: Path, text: str) -> None:
    (repo / DOC).parent.mkdir(parents=True, exist_ok=True)
    (repo / DOC).write_text(text)


def commit(repo: Path, message: str, date: str) -> str:
    git(repo, "add", DOC.as_posix())
    git(repo, "commit", "-q", "-m", message, date=date)
    return git(repo, "rev-parse", "HEAD")


def test_a_committed_document_is_cited_with_its_experiment(repo: Path) -> None:
    write(repo, EXPERIMENT_1)
    added = commit(repo, "pre-register", "2026-12-08T14:46:51-03:00")
    ref = resolve(DOC, "1", repo)
    assert (ref.path, ref.commit, ref.experiment) == ("docs/hypotheses.md", added, "1")
    assert ref.committed_at == datetime.fromisoformat("2026-12-08T14:46:51-03:00")


def test_a_run_cites_the_latest_commit_that_touched_the_document(repo: Path) -> None:
    # Audit Phase 2a, A2: the creation commit lacks a later experiment's hypotheses.
    write(repo, EXPERIMENT_1)
    commit(repo, "pre-register 1", "2026-12-08T14:46:51-03:00")
    write(repo, EXPERIMENT_1 + EXPERIMENT_2)
    latest = commit(repo, "pre-register 2", "2026-12-09T10:00:00-03:00")
    for experiment in ("1", "2"):
        ref = resolve(DOC, experiment, repo)
        assert ref.commit == latest
        assert ref.committed_at == datetime.fromisoformat("2026-12-09T10:00:00-03:00")


def test_an_experiment_without_a_section_in_the_cited_commit_is_refused(repo: Path) -> None:
    write(repo, EXPERIMENT_1)
    commit(repo, "pre-register 1", "2026-12-08T14:46:51-03:00")
    with pytest.raises(HypothesesError, match="no '## Experiment 2' section in commit"):
        resolve(DOC, "2", repo)


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("## Experiment 1: v1 vs v2\n", True),
        ("## Experiment 1\n", True),
        ("## Experiment 1 (ablation)\n", True),
        ("## Experiment 10: later\n", False),
        ("## Experiment 1b: variant\n", False),
        ("### Experiment 1: a subsection\n", False),
        ("See ## Experiment 1 in the text\n", False),
    ],
)
def test_the_section_heading_must_name_exactly_that_experiment(text: str, found: bool) -> None:
    assert has_experiment_section(text, "1") is found


@pytest.mark.parametrize("experiment", ["", "-1", "1 2", "1/2", "x" * 33])
def test_a_malformed_experiment_id_is_refused(repo: Path, experiment: str) -> None:
    write(repo, EXPERIMENT_1)
    commit(repo, "pre-register", "2026-12-08T14:46:51-03:00")
    with pytest.raises(HypothesesError, match="experiment id"):
        resolve(DOC, experiment, repo)


def test_absolute_and_relative_paths_are_normalized(repo: Path) -> None:
    write(repo, EXPERIMENT_1)
    added = commit(repo, "pre-register", "2026-12-08T14:46:51-03:00")
    for path in (
        DOC,
        repo / DOC,
        Path("docs/../docs/hypotheses.md"),
        repo / "docs/./x/../hypotheses.md",
    ):
        ref = resolve(path, "1", repo)
        assert (ref.path, ref.commit) == ("docs/hypotheses.md", added), path


def test_a_path_outside_the_repository_is_refused(repo: Path) -> None:
    # Audit Phase 2a, A2: an outside absolute path used to raise a bare ValueError.
    outside = repo.parent / "outside.md"
    outside.write_text(EXPERIMENT_1)
    for path in (outside, Path("../outside.md")):
        with pytest.raises(HypothesesError, match="outside the repository"):
            resolve(path, "1", repo)


def test_an_untracked_document_is_refused(repo: Path) -> None:
    write(repo, EXPERIMENT_1)
    with pytest.raises(HypothesesError, match="untracked or has uncommitted changes"):
        resolve(DOC, "1", repo)


def test_a_staged_but_uncommitted_document_is_refused(repo: Path) -> None:
    write(repo, EXPERIMENT_1)
    git(repo, "add", DOC.as_posix())
    with pytest.raises(HypothesesError, match="untracked or has uncommitted changes"):
        resolve(DOC, "1", repo)


def test_uncommitted_edits_are_refused(repo: Path) -> None:
    write(repo, EXPERIMENT_1)
    commit(repo, "pre-register", "2026-12-08T14:46:51-03:00")
    write(repo, EXPERIMENT_1 + "H1, edited after the fact\n")
    with pytest.raises(HypothesesError, match="untracked or has uncommitted changes"):
        resolve(DOC, "1", repo)


def test_a_missing_document_is_refused(repo: Path) -> None:
    with pytest.raises(HypothesesError, match="does not exist"):
        resolve(DOC, "1", repo)


def test_an_ignored_document_is_refused(repo: Path) -> None:
    (repo / ".gitignore").write_text("docs/\n")
    write(repo, EXPERIMENT_1)
    with pytest.raises(HypothesesError, match="not in any commit"):
        resolve(DOC, "1", repo)


def test_the_default_document_is_in_this_repository() -> None:
    text = (REPO_ROOT / DEFAULT_HYPOTHESES).read_text(encoding="utf-8")
    assert has_experiment_section(text, "1")
