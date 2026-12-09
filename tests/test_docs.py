"""Docs stay in step with the code and CI (audit findings A7 and A10)."""

import re
from datetime import timedelta
from pathlib import Path

import pytest

from agent_transaction_monitoring.assessment import LOG_FIELDS, format_duration

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "src" / "agent_transaction_monitoring"
DOCS = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
CI = ROOT / ".github" / "workflows" / "ci.yml"

# Backticked module references in headings: `name.py` or `name/`.
MODULE_REF = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*(?:\.py|/))`")


def headings(path: Path) -> list[str]:
    return [line for line in path.read_text().splitlines() if line.startswith("#")]


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.name)
def test_headings_name_only_modules_that_exist(doc: Path) -> None:
    for heading in headings(doc):
        for ref in MODULE_REF.findall(heading):
            assert (PACKAGE_DIR / ref.rstrip("/")).exists(), f"{doc.name}: {heading!r}"


def ci_commands() -> list[str]:
    """Single-line `run:` commands, plus the script each multi-line step runs."""
    text = CI.read_text()
    single = re.findall(r"^\s+run: (?!\|)(.+)$", text, flags=re.MULTILINE)
    scripts = re.findall(r"\b(scripts/[\w./-]+\.py)\b", text)
    return [*single, *scripts]


def readme_quick_start() -> str:
    text = (ROOT / "README.md").read_text()
    section = text[text.index("## Quick start") :]
    return section[: section.index("\n## ", 1)] if "\n## " in section[1:] else section


def test_ci_has_the_expected_commands() -> None:
    commands = ci_commands()
    assert "uv lock --check" in commands
    assert "scripts/check_wheel_prompts.py" in commands


@pytest.mark.parametrize("command", ci_commands())
def test_readme_check_list_covers_every_ci_command(command: str) -> None:
    assert command in readme_quick_start(), command


def test_architecture_logging_section_lists_exactly_the_log_fields() -> None:
    text = (ROOT / "docs" / "architecture.md").read_text()
    section = text[text.index("### Logging") :]
    section = section[: section.index("\n#", 1)]
    paragraphs = section.split("\n\n")
    field_list = next(p for p in paragraphs if p.startswith("`assessment_id`"))
    assert re.findall(r"`(\w+)`", field_list) == list(LOG_FIELDS)
    assert "`transaction_id` is the only transaction field allowed in logs" in section


# Every doc we write, docs/eval included. docs/audits/ holds reports saved verbatim, so it
# is left out; lessons.md quotes a bare reference as the mistake it records.
WRITTEN_DOCS = [*DOCS, *sorted((ROOT / "docs" / "eval").glob("*.md"))]
BARE_REFERENCE = re.compile(r"(?<![\w/-])#\d+\b")


@pytest.mark.parametrize("doc", WRITTEN_DOCS, ids=lambda p: p.name)
def test_pr_and_issue_references_name_their_repository(doc: Path) -> None:
    # lessons.md, 2026-11-25; audit Phase 2a, A5: a bare "#14" can link to another repo.
    assert BARE_REFERENCE.findall(doc.read_text(encoding="utf-8")) == []


def test_architecture_describes_window_gaps_as_they_are_rendered() -> None:
    # Audit Phase 2a, A5: gaps are exact seconds, with microseconds when non-zero.
    assert format_duration(timedelta(seconds=75)) == "75"
    assert format_duration(timedelta(seconds=75, microseconds=500_000)) == "75.500000"
    text = " ".join((ROOT / "docs" / "architecture.md").read_text(encoding="utf-8").split())
    assert "in whole seconds" not in text
    assert "in exact seconds (with microsecond decimals when non-zero)" in text
