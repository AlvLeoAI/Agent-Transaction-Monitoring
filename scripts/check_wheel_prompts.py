"""Check that an installed wheel can load its own prompts and does not ship the evals.

Run it in an environment where the package was installed from the built wheel, not from
the checkout, so a prompt file missing from the wheel is caught (see CLAUDE.md):

    uv build --wheel -o dist
    uv run --isolated --no-project --python 3.12 --with dist/*.whl \
        python -I scripts/check_wheel_prompts.py
"""

import importlib.util
import sys

import agent_transaction_monitoring
from agent_transaction_monitoring.assessment import USER_MESSAGE_BUILDERS
from agent_transaction_monitoring.prompts import (
    CLASSIFIER_FAMILY,
    load_classifier_prompt,
    load_manifest,
)
from agent_transaction_monitoring.settings import Settings


def main() -> int:
    location = agent_transaction_monitoring.__file__ or ""
    if "site-packages" not in location:
        print(f"package imported from {location}, not from an installed wheel", file=sys.stderr)
        return 1
    # The eval harness is not part of the package (audit Phase 2a, A4). Under ``python -I``
    # the checkout is not on sys.path, so a findable ``evals`` came from the wheel.
    if importlib.util.find_spec("evals") is not None:
        print("the evals package is importable: it must not ship in the wheel", file=sys.stderr)
        return 1
    settings = Settings()
    # Every version in the manifest, not only the default: each must ship and match its hash,
    # and each must have a user-message format.
    versions = sorted(load_manifest(settings.prompts_dir / CLASSIFIER_FAMILY))
    missing = [v for v in versions if v not in USER_MESSAGE_BUILDERS]
    if missing:
        print(f"no user message format for prompt versions {missing}", file=sys.stderr)
        return 1
    for version in versions:
        prompt = load_classifier_prompt(settings.prompts_dir, version)
        print(
            f"ok: {prompt.family} {prompt.version} sha256={prompt.sha256} "
            f"from {settings.prompts_dir}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
