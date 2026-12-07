"""SEC-AI-08: every log line the gateway emits about a prompt/response is the redacted form only."""

import logging

import pytest
from medilens_ai_gateway.config import load_config
from medilens_ai_gateway.gateway import CompletionRequest, Gateway, GatewayError
from medilens_ai_gateway.providers import ProviderResult

# Synthetic PII, present in BOTH the prompt and what the provider echoes back.
SECRETS = ("Trần Thị Mai", "012345678901", "mai.test@example.vn", "0912 345 678")
RAW = "Bà Trần Thị Mai, CCCD 012345678901, email mai.test@example.vn, SĐT 0912 345 678"


class Echo:
    """Provider that returns raw PII in its response (and optionally in its error)."""

    def __init__(self, fail: Exception | None = None, confidence: float | None = None) -> None:
        self.fail, self.confidence = fail, confidence

    def complete(self, *, model: str, prompt: str, max_output_tokens: int) -> ProviderResult:
        if self.fail:
            raise self.fail
        return ProviderResult(f"Kết quả cho {RAW}", 5, 5, confidence=self.confidence)


def _req(**kw):
    return CompletionRequest(tenant_id="t1", profile_id="p1", prompt=RAW, **kw)


def _logs(caplog):
    # message + formatted traceback, so exception text cannot hide a leak
    return "\n".join(
        r.getMessage() + (repr(r.exc_info[1]) if r.exc_info else "") for r in caplog.records
    )


def _assert_clean(caplog):
    caplog.set_level(logging.DEBUG)
    text = _logs(caplog)
    assert text, "expected some log output"
    for s in SECRETS:
        assert s not in text, s


@pytest.fixture(autouse=True)
def _debug(caplog):
    caplog.set_level(logging.DEBUG)


def test_success_logs_redacted_prompt_and_response(caplog):
    Gateway(load_config(), Echo()).complete(_req())
    assert "completion" in caplog.text
    _assert_clean(caplog)


def test_cascade_both_tiers_log_redacted(caplog):
    Gateway(load_config(), Echo(confidence=0.01)).complete(_req(tier="auto"))
    assert caplog.text.count("completion model=") == 2
    _assert_clean(caplog)


def test_qa_path_logs_redacted(caplog):
    Gateway(load_config(), Echo()).complete(_req(traffic="qa"))
    _assert_clean(caplog)


def test_guardrail_hit_logs_no_prompt(caplog):
    Gateway(load_config(), Echo()).complete(
        CompletionRequest("t1", "p1", RAW + " tôi nên uống bao nhiêu mg thuốc", traffic="qa")
    )
    _assert_clean(caplog)


def test_provider_error_logs_no_raw_pii(caplog):
    g = Gateway(load_config(), Echo(fail=RuntimeError("upstream rejected: redacted-only")))
    with pytest.raises(GatewayError):
        g.complete(_req())
    # nothing from the prompt may surface even if a log line exists on this path
    for s in SECRETS:
        assert s not in _logs(caplog)


@pytest.mark.parametrize("stage", ["request", "response"])
def test_redaction_failure_logs_no_raw_pii(caplog, stage):
    from medilens_ai_gateway.redaction import redact

    def flaky(text: str) -> str:
        if stage == "request" or text.startswith("Kết quả"):
            raise RuntimeError(f"redactor crashed on: {text}")  # exception text holds raw PII
        return redact(text)

    with pytest.raises(GatewayError):
        Gateway(load_config(), Echo(), redactor=flaky).complete(_req())
    assert "redaction_failed" in caplog.text
    _assert_clean(caplog)
