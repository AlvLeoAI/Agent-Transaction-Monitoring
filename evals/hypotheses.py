"""Pre-registered hypotheses: the committed document a live run tests.

Every live run names its experiment and cites its hypotheses document at the latest commit
that touched the document when the run started, so the commit timestamp shows that the
hypotheses the run tests existed before its results. The cited commit's version of the
document must contain the experiment's ``## Experiment <id>`` section. The report header
carries the reference instead of a copy of the hypotheses. The runner refuses a document
that is outside the repository, missing, untracked or has uncommitted changes: a run can
only cite what is committed.
"""

import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Annotated, Final

from pydantic import AwareDatetime, Field

from agent_transaction_monitoring.domain import FrozenModel

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
DEFAULT_HYPOTHESES: Final = Path("docs/eval/experiment-hypotheses.md")

EXPERIMENT_ID_PATTERN: Final = r"^[A-Za-z0-9][A-Za-z0-9.-]{0,31}$"

CommitSha = Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]
ExperimentId = Annotated[str, Field(pattern=EXPERIMENT_ID_PATTERN)]


class HypothesesError(Exception):
    """The hypotheses document cannot be cited: missing, uncommitted or not in git."""


class HypothesesRef(FrozenModel):
    path: str  # relative to the repository root, with forward slashes
    commit: CommitSha  # the latest commit that touched the document when the run started
    committed_at: AwareDatetime  # that commit's committer date
    # The experiment the run tests; its section is in the cited commit's version of the
    # document. None only in runs recorded before the runner required it (Experiment 1),
    # whose citation is kept exactly as recorded.
    experiment: ExperimentId | None = None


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


def _relative(path: Path, repo: Path) -> Path:
    """``path`` relative to the repository root; a relative ``path`` is taken from the root."""
    root = repo.resolve()
    target = (root / path).resolve()  # joining an absolute path keeps it as it is
    try:
        return target.relative_to(root)
    except ValueError:
        raise HypothesesError(f"hypotheses document {path} is outside the repository") from None


def has_experiment_section(text: str, experiment: str) -> bool:
    """Whether ``text`` has a ``## Experiment <id>`` heading for exactly this id."""
    heading = rf"^## Experiment {re.escape(experiment)}(?=[:\s]|$)"
    return re.search(heading, text, flags=re.MULTILINE) is not None


def resolve(path: Path, experiment: str, repo: Path = REPO_ROOT) -> HypothesesRef:
    """The reference for ``path``: refuses unless it is committed, unchanged since, and its
    cited version has a section for ``experiment``."""
    if re.fullmatch(EXPERIMENT_ID_PATTERN, experiment) is None:
        raise HypothesesError(
            f"experiment id {experiment!r} must be 1 to 32 letters, digits, dots or hyphens"
        )
    relative = _relative(path, repo)
    rel = relative.as_posix()
    if not (repo / relative).is_file():
        raise HypothesesError(f"hypotheses document {rel} does not exist")
    if _git(repo, "status", "--porcelain", "--", rel).strip():
        raise HypothesesError(
            f"hypotheses document {rel} is untracked or has uncommitted changes: "
            "commit it before the run"
        )
    latest = _git(repo, "log", "-n", "1", "--format=%H %cI", "--", rel).split()
    if not latest:
        raise HypothesesError(f"hypotheses document {rel} is not in any commit")
    commit, committed_at = latest
    if not has_experiment_section(_git(repo, "show", f"{commit}:{rel}"), experiment):
        raise HypothesesError(
            f"hypotheses document {rel} has no '## Experiment {experiment}' section "
            f"in commit {commit[:12]}"
        )
    return HypothesesRef(
        path=rel,
        commit=commit,
        committed_at=datetime.fromisoformat(committed_at),
        experiment=experiment,
    )
