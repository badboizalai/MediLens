"""R7-F1: standalone DB entrypoints refuse a superuser/BYPASSRLS login outside ENV=local."""

from collections.abc import Callable

import pytest
from medilens.shared import api_events_consumer, outbox_relay

from tests.db.conftest import pg_url  # noqa: F401  (Testcontainers fixture)

MAINS = [api_events_consumer.main, outbox_relay.main]


class _Started(BaseException):  # BaseException: the relay loop swallows Exception
    pass


def _stop(*_a: object, **_k: object) -> None:
    raise _Started


@pytest.fixture
def env(pg_url: str, monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:  # noqa: F811
    monkeypatch.setenv("DATABASE_URL", pg_url)  # the Testcontainers login is a superuser
    for k, v in {
        "API_EVENTS_QUEUE_URL": "http://localhost/q",
        "WORKER_QUEUE_URL": "http://localhost/q",
        "RESULTS_BUCKET": "synthetic",
        "AWS_DEFAULT_REGION": "ap-southeast-1",
    }.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(api_events_consumer, "consume_once", _stop)
    monkeypatch.setattr(outbox_relay, "relay_once", _stop)
    return monkeypatch


@pytest.mark.parametrize("main", MAINS)
@pytest.mark.parametrize("value", ["prod", "staging", "dev", None])
def test_refused_outside_local(
    env: pytest.MonkeyPatch, main: Callable[[], None], value: str | None
) -> None:
    if value is None:
        env.delenv("ENV", raising=False)  # unset ENV counts as non-local
    else:
        env.setenv("ENV", value)
    with pytest.raises(RuntimeError, match="BYPASSRLS"):
        main()


@pytest.mark.parametrize("main", MAINS)
def test_local_still_starts(env: pytest.MonkeyPatch, main: Callable[[], None]) -> None:
    env.setenv("ENV", "local")
    with pytest.raises(_Started):
        main()
