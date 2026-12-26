"""One real call to the Anthropic API.

Skipped unless ATM_LIVE_TESTS=1 and ANTHROPIC_API_KEY are both set, and always skipped
when CI is set (GitHub Actions sets it). Run by hand, loading the key from .env for this
one command only:

    ATM_LIVE_TESTS=1 uv run --env-file .env pytest -m live -q -s

The call uses the configured settings, so ``ATM_MODEL``, ``ATM_EFFORT``, ``ATM_MAX_TOKENS``
and ``ATM_PROMPT_VERSION`` choose what is tested; the summary prints what was sent.

It assesses a benign transaction from the normal fixture, so anything other than a
``valid`` assessment is a defect: a refusal here means the prompt or request is wrong.
It says nothing about assessment quality (that is Phase 2's evals). ``-s`` shows the
printed summary; pytest also shows it when the test fails.
"""

import os
from datetime import UTC, datetime

import pytest

from agent_transaction_monitoring.assessment import TransactionAssessor, ValidationStatus
from agent_transaction_monitoring.domain import AssessmentContext, Transaction
from agent_transaction_monitoring.llm_client import build_messages_client
from agent_transaction_monitoring.prompts import load_classifier_prompt
from agent_transaction_monitoring.settings import Settings

pytestmark = [
    pytest.mark.live,
    pytest.mark.integration,
    pytest.mark.skipif(
        os.environ.get("ATM_LIVE_TESTS") != "1"
        or not os.environ.get("ANTHROPIC_API_KEY")
        or bool(os.environ.get("CI")),
        reason="live test: set ATM_LIVE_TESTS=1 and ANTHROPIC_API_KEY, outside CI",
    ),
]


def test_live_assessment_of_a_benign_transaction(
    normal_transactions: list[Transaction],
) -> None:
    settings = Settings()
    assessor = TransactionAssessor(
        build_messages_client(settings),
        settings,
        load_classifier_prompt(settings.prompts_dir, settings.prompt_version),
        lambda: datetime.now(UTC),
    )
    tx = normal_transactions[0]
    a = assessor.assess(tx, [], [], AssessmentContext.build(tx, None, ()))

    print(
        "\nlive assessment:"
        f" status={a.validation_status.value}"
        f" stop_reason={a.stop_reason}"
        f" requested_model={a.requested_model}"
        f" model={a.model}"
        f" prompt_version={a.prompt_version}"
        f" effort={a.request_parameters.effort}"
        f" max_tokens={a.request_parameters.max_tokens}"
        f" request_id={a.request_id}"
        f" usage={a.usage.model_dump() if a.usage else None}"
        f" thinking_block_count={a.thinking_block_count}"
        f" thinking_tokens={a.thinking_tokens}"
        f" cost_micro_usd={a.cost_micro_usd}"
        f" errors={list(a.validation_errors)}"
        f" refusal_category={a.refusal_category}"
    )

    assert a.validation_status is ValidationStatus.VALID
    assert a.assessment is not None
    # The served model is the requested one, or a dated snapshot of it.
    assert a.requested_model == settings.model
    assert a.model is not None
    assert a.model == a.requested_model or a.model.startswith(f"{a.requested_model}-")
    assert a.request_id
    assert a.usage is not None and a.usage.output_tokens > 0
    assert a.cost_micro_usd > 0
