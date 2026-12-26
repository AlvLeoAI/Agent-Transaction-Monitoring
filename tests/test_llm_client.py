"""The adapter, exercised through the real SDK with an in-memory HTTP transport.

This pins down the request body that actually leaves the process, which is what the
audit record claims was sent. No socket is opened.
"""

import json
import logging
from typing import Any

import anthropic
import httpx2
import pytest

from agent_transaction_monitoring.assessment import (
    OUTPUT_JSON_SCHEMA,
    ModelAssessment,
    TransactionAssessor,
)
from agent_transaction_monitoring.domain import Transaction
from agent_transaction_monitoring.llm_client import (
    AnthropicMessagesClient,
    build_messages_client,
)
from agent_transaction_monitoring.prompts import Prompt
from agent_transaction_monitoring.settings import Settings

from support import VALID_OUTPUT, fixed_clock, no_context

RESPONSE_BODY: dict[str, Any] = {
    "id": "msg_wire",
    "type": "message",
    "role": "assistant",
    "model": "claude-haiku-5-5",
    "content": [
        {"type": "thinking", "thinking": "", "signature": "sig"},
        {"type": "text", "text": json.dumps(VALID_OUTPUT)},
    ],
    "stop_reason": "end_turn",
    "stop_sequence": None,
    "stop_details": None,
    "usage": {"input_tokens": 900, "output_tokens": 120},
}


class Recorder:
    def __init__(self, status: int = 200, body: dict[str, Any] | None = None) -> None:
        self.status = status
        self.body = RESPONSE_BODY if body is None else body
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return httpx2.Response(self.status, json=self.body, headers={"request-id": "req_wire_0001"})


def wire_assessor(recorder: Recorder, settings: Settings, prompt: Prompt) -> TransactionAssessor:
    sdk = anthropic.Anthropic(
        api_key="test-key-not-real",
        max_retries=0,
        http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(recorder)),
    )
    return TransactionAssessor(AnthropicMessagesClient(sdk), settings, prompt, fixed_clock)


@pytest.fixture
def wire(
    settings: Settings, classifier_prompt: Prompt, injection_transaction: Transaction
) -> tuple[dict[str, Any], ModelAssessment]:
    """The JSON body that left the process, and the assessment recorded for it."""
    recorder = Recorder()
    assessment = wire_assessor(recorder, settings, classifier_prompt).assess(
        injection_transaction, [], [], no_context(injection_transaction)
    )
    assert assessment.validation_status == "valid"
    assert assessment.request_id == "req_wire_0001"
    (request,) = recorder.requests
    assert request.url.path == "/v1/messages"
    body: dict[str, Any] = json.loads(request.content)
    return body, assessment


@pytest.fixture
def sent(wire: tuple[dict[str, Any], ModelAssessment]) -> dict[str, Any]:
    return wire[0]


def test_sampling_parameters_are_absent_and_recorded_as_null(
    wire: tuple[dict[str, Any], ModelAssessment],
) -> None:
    body, assessment = wire
    params = assessment.request_parameters
    for key in ("temperature", "top_p", "top_k"):
        assert key not in body
        assert getattr(params, key) is None


def test_recorded_thinking_and_effort_are_what_was_sent(
    wire: tuple[dict[str, Any], ModelAssessment],
) -> None:
    body, assessment = wire
    params = assessment.request_parameters
    assert body["thinking"] == params.thinking.model_dump() == {"type": "adaptive"}
    assert body["output_config"]["effort"] == params.effort == "low"
    assert body["max_tokens"] == params.max_tokens


def test_body_matches_settings_and_schema(sent: dict[str, Any], settings: Settings) -> None:
    assert sent["model"] == settings.model
    assert sent["max_tokens"] == settings.max_tokens
    assert sent["output_config"] == {
        "effort": settings.effort,
        "format": {"type": "json_schema", "schema": OUTPUT_JSON_SCHEMA},
    }
    assert "stream" not in sent or sent["stream"] is False


def test_single_user_turn_and_no_prefill(sent: dict[str, Any], classifier_prompt: Prompt) -> None:
    assert sent["system"] == classifier_prompt.text
    assert [m["role"] for m in sent["messages"]] == ["user"]
    assert "<transaction_memo>" in sent["messages"][0]["content"]


def test_http_error_becomes_api_error_record(
    settings: Settings, classifier_prompt: Prompt, injection_transaction: Transaction
) -> None:
    recorder = Recorder(
        status=400,
        body={"type": "error", "error": {"type": "invalid_request_error", "message": "bad"}},
    )
    assessment = wire_assessor(recorder, settings, classifier_prompt).assess(
        injection_transaction, [], [], no_context(injection_transaction)
    )
    assert assessment.validation_status == "api_error"
    assert assessment.error_type == "BadRequestError"
    assert assessment.error_status_code == 400
    assert assessment.request_id == "req_wire_0001"


# --- Claude Sonnet 5.6 responses, through the real SDK ------------------------------------

SONNET = "claude-sonnet-5-6"
THINKING_CANARY = "CANARY-thinking-text-must-not-be-kept"
SIGNATURE_CANARY = "CANARY-signature-must-not-be-kept"
REDACTED_CANARY = "CANARY-redacted-data-must-not-be-kept"
THINKING_CANARIES = (THINKING_CANARY, SIGNATURE_CANARY, REDACTED_CANARY)


def sonnet_body(stop_reason: str, text: str = json.dumps(VALID_OUTPUT)) -> dict[str, Any]:
    """A Sonnet 5.6 response as the API sends it: thinking blocks first, then the answer."""
    return {
        "id": "msg_sonnet",
        "type": "message",
        "role": "assistant",
        "model": SONNET,
        "content": [
            {"type": "thinking", "thinking": THINKING_CANARY, "signature": SIGNATURE_CANARY},
            {"type": "redacted_thinking", "data": REDACTED_CANARY},
            {"type": "thinking", "thinking": f"more {THINKING_CANARY}", "signature": "sig-2"},
            {"type": "text", "text": text},
        ],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "stop_details": None,
        "usage": {
            "input_tokens": 900,
            "output_tokens": 500,
            "output_tokens_details": {"thinking_tokens": 380},
        },
    }


def sonnet_assess(
    body: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    classifier_prompt: Prompt,
    tx: Transaction,
) -> tuple[dict[str, Any], ModelAssessment]:
    monkeypatch.setenv("ATM_MODEL", SONNET)
    recorder = Recorder(body=body)
    assessment = wire_assessor(recorder, Settings(), classifier_prompt).assess(
        tx, [], [], no_context(tx)
    )
    (request,) = recorder.requests
    sent: dict[str, Any] = json.loads(request.content)
    return sent, assessment


def assert_no_thinking_text(assessment: ModelAssessment, caplog: pytest.LogCaptureFixture) -> None:
    stored = assessment.model_dump_json()
    logged = " ".join(f"{r.getMessage()} {vars(r)}" for r in caplog.records)
    for canary in THINKING_CANARIES:
        assert canary not in stored
        assert canary not in logged


def test_a_sonnet_5_6_response_with_thinking_blocks_is_parsed(
    monkeypatch: pytest.MonkeyPatch,
    classifier_prompt: Prompt,
    injection_transaction: Transaction,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.DEBUG):
        sent, assessment = sonnet_assess(
            sonnet_body("end_turn"), monkeypatch, classifier_prompt, injection_transaction
        )
    assert sent["model"] == SONNET
    assert sent["thinking"] == {"type": "adaptive"}
    assert assessment.validation_status == "valid"
    assert assessment.assessment is not None
    assert assessment.assessment.model_dump(mode="json") == VALID_OUTPUT
    assert (assessment.requested_model, assessment.model, assessment.priced_as) == (
        SONNET,
        SONNET,
        SONNET,
    )
    # The answer is the text block alone; the three thinking blocks are only counted.
    assert assessment.raw_output == json.dumps(VALID_OUTPUT)
    assert assessment.thinking_block_count == 3
    assert assessment.thinking_tokens == 380
    # 900 * $2/M + 500 * $10/M = 6800 micro-USD; thinking tokens are output tokens.
    assert assessment.usage is not None
    assert assessment.usage.output_tokens == 500
    assert assessment.cost_micro_usd == 6800
    assert_no_thinking_text(assessment, caplog)


THINKING_TOKEN_REPORTS: dict[str, tuple[dict[str, Any], int | None]] = {
    "reported": ({"output_tokens_details": {"thinking_tokens": 380}}, 380),
    "reported as zero": ({"output_tokens_details": {"thinking_tokens": 0}}, 0),
    "no details object": ({}, None),
    "null details": ({"output_tokens_details": None}, None),
    "details without the count": ({"output_tokens_details": {}}, None),
    "null count": ({"output_tokens_details": {"thinking_tokens": None}}, None),
    "count that is not a number": ({"output_tokens_details": {"thinking_tokens": "many"}}, None),
    "negative count": ({"output_tokens_details": {"thinking_tokens": -1}}, None),
    "fractional count": ({"output_tokens_details": {"thinking_tokens": 1.5}}, None),
}
# Not covered: the SDK itself turns a numeric string or a boolean into an integer before the
# application sees it, as it does for every token count.


@pytest.mark.parametrize("case", THINKING_TOKEN_REPORTS.values(), ids=THINKING_TOKEN_REPORTS.keys())
def test_thinking_tokens_are_what_the_api_reported_and_never_a_made_up_zero(
    case: tuple[dict[str, Any], int | None],
    monkeypatch: pytest.MonkeyPatch,
    classifier_prompt: Prompt,
    injection_transaction: Transaction,
) -> None:
    reported, expected = case
    body = sonnet_body("end_turn")
    body["usage"] = {"input_tokens": 900, "output_tokens": 500, **reported}
    _, assessment = sonnet_assess(body, monkeypatch, classifier_prompt, injection_transaction)
    assert assessment.validation_status == "valid"
    assert assessment.thinking_tokens == expected
    assert (assessment.thinking_tokens is None) == (expected is None)
    # Whatever was reported, the response is priced on its output tokens alone.
    assert assessment.cost_micro_usd == 6800


def test_schema_enforcement_failed_is_stored_and_never_used(
    monkeypatch: pytest.MonkeyPatch,
    classifier_prompt: Prompt,
    injection_transaction: Transaction,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The text is a perfectly valid answer: the stop reason alone must keep it from being used.
    body = sonnet_body("schema_enforcement_failed")
    with caplog.at_level(logging.DEBUG):
        _, assessment = sonnet_assess(body, monkeypatch, classifier_prompt, injection_transaction)
    assert assessment.stop_reason == "schema_enforcement_failed"
    assert assessment.validation_status == "unexpected_stop_reason"
    assert assessment.assessment is None
    assert assessment.validation_errors == ()
    # Stored as evidence: the raw text, its hash, the usage and the cost of a billed call.
    assert assessment.raw_output == json.dumps(VALID_OUTPUT)
    assert assessment.raw_output_sha256 is not None
    assert assessment.thinking_block_count == 3
    assert assessment.thinking_tokens == 380
    assert assessment.cost_micro_usd == 6800
    (warning,) = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert warning.getMessage() == (
        "model assessment not valid: status=unexpected_stop_reason request_id=req_wire_0001"
    )
    assert vars(warning)["stop_reason"] == "schema_enforcement_failed"
    assert_no_thinking_text(assessment, caplog)


def test_startup_builds_one_configured_client(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    client = build_messages_client(settings)
    assert isinstance(client, AnthropicMessagesClient)
    assert client._client.max_retries == settings.max_retries
    assert client._client.timeout == settings.request_timeout_seconds
