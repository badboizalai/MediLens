"""SEC-AI-07: per-provider circuit breaker (injected clock, no sleeping)."""

import time
from dataclasses import replace

import pytest
from medilens_ai_gateway.config import (
    DEFAULT_BREAKER_COOLDOWN_S,
    DEFAULT_BREAKER_FAILURES,
    load_config,
)
from medilens_ai_gateway.gateway import CompletionRequest, Gateway, GatewayError
from medilens_ai_gateway.providers import StubProvider

N, COOL = 3, 30.0


class Flaky(StubProvider):
    def __init__(self) -> None:
        super().__init__()
        self.fail = True
        self.hang = False

    def complete(self, **kw):
        if self.hang:
            time.sleep(0.3)
        if self.fail:
            self.calls.append(kw)
            raise RuntimeError("boom")
        return super().complete(**kw)


class Clock:
    t = 1000.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def setup():
    cfg = replace(load_config(), breaker_failures=N, breaker_cooldown_s=COOL, timeout_s=0.05)
    prov, clock = Flaky(), Clock()
    return Gateway(cfg, prov, clock=clock), prov, clock


def ask(g, n=0, **kw):
    return g.complete(CompletionRequest("t", "p", f"q{n}", **kw))  # distinct prompt: no cache hit


def trip(g):
    for i in range(N):
        with pytest.raises(GatewayError) as e:
            ask(g, 100 + i)
        assert e.value.code == "provider_error"


def code(g, n):
    with pytest.raises(GatewayError) as e:
        ask(g, n)
    return e.value.code


def test_defaults_are_named_constants():
    cfg = load_config()
    assert cfg.breaker_failures == DEFAULT_BREAKER_FAILURES >= 2
    assert cfg.breaker_cooldown_s == DEFAULT_BREAKER_COOLDOWN_S > 0


def test_opens_after_n_failures_and_fails_fast(setup):
    g, prov, _ = setup
    trip(g)
    calls = len(prov.calls)
    with pytest.raises(GatewayError) as e:
        ask(g, 99)
    assert e.value.code == "provider_unavailable" and len(prov.calls) == calls
    assert e.value.retry_after_s == int(COOL)


def test_stays_closed_below_threshold_and_success_resets_count(setup):
    g, prov, _ = setup
    for i in range(N - 1):
        assert code(g, i) == "provider_error"
    prov.fail = False
    ask(g, 50)  # success resets the consecutive count
    prov.fail = True
    for i in range(N - 1):
        assert code(g, 60 + i) == "provider_error"


def test_half_open_probe_success_closes(setup):
    g, prov, clock = setup
    trip(g)
    clock.t += COOL
    prov.fail = False
    assert ask(g, 70).text.startswith("stub:")
    assert ask(g, 71).text.startswith("stub:")  # closed again


def test_half_open_probe_failure_reopens_for_another_cooldown(setup):
    g, prov, clock = setup
    trip(g)
    clock.t += COOL
    assert code(g, 80) == "provider_error"  # the probe reaches the provider and fails
    n = len(prov.calls)
    assert code(g, 81) == "provider_unavailable" and len(prov.calls) == n
    clock.t += COOL - 1
    assert code(g, 82) == "provider_unavailable"
    clock.t += 1
    assert code(g, 83) == "provider_error"  # next probe


def test_only_one_probe_while_half_open(setup):
    g, prov, clock = setup
    trip(g)
    clock.t += COOL
    g._breaker_for("primary").allow()  # a probe is now in flight
    assert code(g, 84) == "provider_unavailable"


def test_still_open_just_before_cooldown(setup):
    g, _, clock = setup
    trip(g)
    clock.t += COOL - 0.1
    assert code(g, 90) == "provider_unavailable"


def test_timeouts_count_as_failures(setup):
    g, prov, _ = setup
    prov.fail, prov.hang = False, True
    for i in range(N):
        assert code(g, i) == "provider_timeout"
    assert code(g, 99) == "provider_unavailable"


def test_breaker_is_per_provider(setup):
    g, _, _ = setup
    other = StubProvider()
    g.fallback_providers["bedrock"] = other
    trip(g)  # primary is open

    class Switch:
        def provider(self):
            return "bedrock"

    g.fallback = Switch()
    g.config = replace(g.config, provider_allowlist=frozenset({"bedrock"}))
    assert ask(g, 5).text.startswith("stub:") and len(other.calls) == 1


def test_open_breaker_still_serves_cache(setup):
    g, prov, _ = setup
    prov.fail = False
    ask(g, 1)
    prov.fail = True
    trip(g)
    assert ask(g, 1).cached  # cache is checked before the provider path


def test_qa_fast_fail_does_not_charge_quota(setup):
    g, _, _ = setup
    trip(g)
    before = g.quota._usage(("t", "p"))
    with pytest.raises(GatewayError) as e:
        ask(g, 7, traffic="qa")
    assert e.value.code == "provider_unavailable"
    assert g.quota._usage(("t", "p")) == before


def test_emits_provider_failure_metric_per_attempt(setup, caplog):
    """R17-20: AiProviderFailure (1 fail / 0 ok, incl. circuit-open) feeds the availability alarm."""
    import json

    caplog.set_level("INFO", logger="medilens.ai_gateway")
    g, prov, _ = setup
    trip(g)  # N provider_error
    code(g, 200)  # circuit open: fail fast
    prov.fail = False
    g.clock.t += COOL + 1
    ask(g, 300)  # probe succeeds
    ev = [
        json.loads(r.getMessage()) for r in caplog.records if r.getMessage().startswith('{"_aws"')
    ]
    assert [e["AiProviderFailure"] for e in ev if "AiProviderFailure" in e] == [1] * N + [1, 0]
