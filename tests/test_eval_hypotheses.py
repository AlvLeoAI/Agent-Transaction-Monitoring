"""Citing pre-registered hypotheses: only a committed, unchanged document can be cited.

These tests build a throwaway git repository, so they do not depend on the checkout.
"""

import os
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from evals.hypotheses import DEFAULT_HYPOTHESES, REPO_ROOT, HypothesesError, resolve

DOC = Path("docs/hypotheses.md")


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
    git(tmp_path, "init", "-q")
    (tmp_path / "README.md").write_text("repo\n")
    git(tmp_path, "add", "README.md")
    git(tmp_path, "commit", "-q", "-m", "init", date="2026-12-01T10:00:00+00:00")
    return tmp_path


def write(repo: Path, text: str) -> None:
    (repo / DOC).parent.mkdir(parents=True, exist_ok=True)
    (repo / DOC).write_text(text)


def commit(repo: Path, message: str, date: str) -> str:
    git(repo, "add", DOC.as_posix())
    git(repo, "commit", "-q", "-m", message, date=date)
    return git(repo, "rev-parse", "HEAD")


def test_a_committed_document_cites_the_commit_that_added_it(repo: Path) -> None:
    write(repo, "H1\n")
    added = commit(repo, "pre-register", "2026-12-08T14:46:51-03:00")
    write(repo, "H1\n\nResults: ...\n")
    commit(repo, "record results", "2026-12-09T09:00:00-03:00")
    ref = resolve(DOC, repo)
    assert (ref.path, ref.commit) == ("docs/hypotheses.md", added)
    assert ref.committed_at == datetime.fromisoformat("2026-12-08T14:46:51-03:00")


def test_an_absolute_path_inside_the_repository_works(repo: Path) -> None:
    write(repo, "H1\n")
    added = commit(repo, "pre-register", "2026-12-08T14:46:51-03:00")
    assert resolve(repo / DOC, repo).commit == added


def test_an_untracked_document_is_refused(repo: Path) -> None:
    write(repo, "H1\n")
    with pytest.raises(HypothesesError, match="untracked or has uncommitted changes"):
        resolve(DOC, repo)


def test_a_staged_but_uncommitted_document_is_refused(repo: Path) -> None:
    write(repo, "H1\n")
    git(repo, "add", DOC.as_posix())
    with pytest.raises(HypothesesError, match="untracked or has uncommitted changes"):
        resolve(DOC, repo)


def test_uncommitted_edits_are_refused(repo: Path) -> None:
    write(repo, "H1\n")
    commit(repo, "pre-register", "2026-12-08T14:46:51-03:00")
    write(repo, "H1, edited after the fact\n")
    with pytest.raises(HypothesesError, match="untracked or has uncommitted changes"):
        resolve(DOC, repo)


def test_a_missing_document_is_refused(repo: Path) -> None:
    with pytest.raises(HypothesesError, match="does not exist"):
        resolve(DOC, repo)


def test_an_ignored_document_is_refused(repo: Path) -> None:
    (repo / ".gitignore").write_text("docs/\n")
    write(repo, "H1\n")
    with pytest.raises(HypothesesError, match="not in any commit"):
        resolve(DOC, repo)


def test_the_default_document_is_in_this_repository() -> None:
    assert (REPO_ROOT / DEFAULT_HYPOTHESES).is_file()
