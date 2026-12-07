import httpx
import pytest
from medilens.core.flags import FlagReader

REQ = httpx.Request("GET", "http://agent/x")


class Clock:
    t = 0.0

    def __call__(self) -> float:
        return self.t


def ok(body: object) -> httpx.Response:
    return httpx.Response(200, json=body, request=REQ)


def make(
    clock: Clock, mp: pytest.MonkeyPatch, resp: object, calls: list[int] | None = None
) -> FlagReader:
    def fake_get(url: str, timeout: float) -> httpx.Response:
        if calls is not None:
            calls.append(1)
        if isinstance(resp, Exception):
            raise resp
        assert isinstance(resp, httpx.Response)
        return resp

    mp.setattr(httpx, "get", fake_get)
    return FlagReader("http://agent/x", lambda n: n == "dflt", clock=clock, ttl=60)


def test_reachable_value_wins_and_missing_uses_default(monkeypatch: pytest.MonkeyPatch) -> None:
    r = make(
        Clock(), monkeypatch, ok({"ct_enabled": {"enabled": True}, "dflt": {"enabled": False}})
    )
    assert r.enabled("ct_enabled") is True
    assert r.enabled("dflt") is False
    assert r.enabled("absent") is False


@pytest.mark.parametrize(
    "resp",
    [
        httpx.ConnectTimeout("t"),
        httpx.ConnectError("c"),
        ok(["not", "a", "map"]),
        httpx.Response(200, content=b"{oops", request=REQ),
        httpx.Response(500, request=REQ),
    ],
)
def test_failure_returns_default(monkeypatch: pytest.MonkeyPatch, resp: object) -> None:
    r = make(Clock(), monkeypatch, resp)
    assert r.enabled("dflt") is True
    assert r.enabled("ct_enabled") is False


def test_cache_within_ttl_and_refresh_after(monkeypatch: pytest.MonkeyPatch) -> None:
    clock, calls = Clock(), []
    r = make(clock, monkeypatch, ok({"f": {"enabled": True}}), calls)
    r.enabled("f")
    clock.t = 59
    r.enabled("f")
    assert len(calls) == 1
    clock.t = 60
    r.enabled("f")
    assert len(calls) == 2


def test_empty_url_never_fetches(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*a: object, **k: object) -> None:
        raise AssertionError("fetched")

    monkeypatch.setattr(httpx, "get", boom)
    assert FlagReader("", lambda n: True).enabled("x") is True
