import pytest
from pydantic import ValidationError

from agent_transaction_monitoring.settings import DEFAULT_MODEL, MODEL_PRICING, Settings


def test_defaults() -> None:
    settings = Settings()
    assert settings.model == DEFAULT_MODEL == "claude-haiku-5-5"
    assert settings.effort == "low"
    assert settings.prompt_version == "v1"


def test_environment_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATM_EFFORT", "medium")
    monkeypatch.setenv("ATM_MAX_TOKENS", "4096")
    settings = Settings()
    assert (settings.effort, settings.max_tokens) == ("medium", 4096)


def test_unpriced_model_is_rejected_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ATM_MODEL", "claude-unpriced")
    with pytest.raises(ValidationError, match="no pricing"):
        Settings()


def test_every_priced_model_has_integer_prices() -> None:
    for pricing in MODEL_PRICING.values():
        for card in (pricing.standard, pricing.long_context):
            assert all(isinstance(v, int) for v in card.model_dump().values())


def test_sonnet_5_6_is_priced_as_the_pricing_page_lists_it(monkeypatch: pytest.MonkeyPatch) -> None:
    # $2 input, $10 output, $2.50 5-minute cache writes, $0.10 cache hits per million tokens.
    pricing = MODEL_PRICING["claude-sonnet-5-6"]
    assert pricing.standard.model_dump() == {
        "input": 2_000_000,
        "output": 10_000_000,
        "cache_write_5m": 2_500_000,
        "cache_read": 100_000,
    }
    # One row on the page: no price by prompt length.
    assert pricing.long_context == pricing.standard
    monkeypatch.setenv("ATM_MODEL", "claude-sonnet-5-6")
    assert Settings().model == "claude-sonnet-5-6"


def test_the_default_model_is_unchanged() -> None:
    assert DEFAULT_MODEL == "claude-haiku-5-5"
    assert Settings().model == DEFAULT_MODEL


def test_settings_are_frozen() -> None:
    settings = Settings()
    with pytest.raises(ValidationError):
        settings.model = "other"  # type: ignore[misc]
