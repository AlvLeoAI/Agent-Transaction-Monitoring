"""The wheel check refuses a wheel that ships the eval harness (audit Phase 2a, A4).

The check itself runs in CI against the built wheel under ``python -I``. Here it runs in
the test environment, where ``evals`` is importable from the checkout, which is exactly
what an installed wheel that shipped ``evals`` would look like.
"""

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

import agent_transaction_monitoring

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_wheel_prompts.py"
INSTALLED = "/venv/lib/python3.12/site-packages/agent_transaction_monitoring/__init__.py"


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_wheel_prompts", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def as_if_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the package look as if it came from site-packages, as it does in CI."""
    monkeypatch.setattr(agent_transaction_monitoring, "__file__", INSTALLED)


@pytest.mark.usefixtures("as_if_installed")
def test_the_check_fails_when_evals_is_importable(capsys: pytest.CaptureFixture[str]) -> None:
    assert importlib.util.find_spec("evals") is not None  # the premise: from the checkout
    assert load_script().main() == 1
    assert "evals package is importable" in capsys.readouterr().err


@pytest.mark.usefixtures("as_if_installed")
def test_the_check_passes_when_evals_is_absent(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    real = importlib.util.find_spec

    def without_evals(name: str, package: str | None = None) -> Any:
        return None if name == "evals" else real(name, package)

    monkeypatch.setattr(importlib.util, "find_spec", without_evals)
    assert load_script().main() == 0
    assert "ok: classifier v2" in capsys.readouterr().out
