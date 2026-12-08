"""Pre-registered hypotheses: the committed document a live run tests.

Every live run cites its hypotheses document and the commit that added it, so the commit
timestamp shows the hypotheses existed before the results. The report header carries the
reference instead of a copy of the hypotheses. The runner refuses a document that is
missing, untracked, or has uncommitted changes: a run can only cite what is committed.
"""

import subprocess
from datetime import datetime
from pathlib import Path
from typing import Annotated, Final

from pydantic import AwareDatetime, Field

from agent_transaction_monitoring.domain import FrozenModel

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
DEFAULT_HYPOTHESES: Final = Path("docs/eval/experiment-hypotheses.md")

CommitSha = Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]


class HypothesesError(Exception):
    """The hypotheses document cannot be cited: missing, uncommitted or not in git."""


class HypothesesRef(FrozenModel):
    path: str  # relative to the repository root, with forward slashes
    commit: CommitSha  # the commit that added the document
    committed_at: AwareDatetime  # that commit's committer date


def _git(repo: Path, *args: str) -> str:
    # Read-only git commands with fixed arguments, run on the user's own repository.
    result = subprocess.run(  # noqa: S603
        ["git", "-C", str(repo), *args],  # noqa: S607
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise HypothesesError(f"git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout


def resolve(path: Path, repo: Path = REPO_ROOT) -> HypothesesRef:
    """The reference for ``path``: refuses unless it is committed and unchanged since."""
    relative = path.resolve().relative_to(repo.resolve()) if path.is_absolute() else path
    rel = relative.as_posix()
    if not (repo / relative).is_file():
        raise HypothesesError(f"hypotheses document {rel} does not exist")
    if _git(repo, "status", "--porcelain", "--", rel).strip():
        raise HypothesesError(
            f"hypotheses document {rel} is untracked or has uncommitted changes: "
            "commit it before the run"
        )
    added = _git(repo, "log", "--diff-filter=A", "--reverse", "--format=%H %cI", "--", rel)
    lines = added.splitlines()
    if not lines:
        raise HypothesesError(f"hypotheses document {rel} is not in any commit")
    commit, committed_at = lines[0].split()
    return HypothesesRef(path=rel, commit=commit, committed_at=datetime.fromisoformat(committed_at))
