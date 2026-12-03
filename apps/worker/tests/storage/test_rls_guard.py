"""R7-F1: the worker refuses a superuser/BYPASSRLS DB login outside ENV=local."""

import pytest
from medilens_worker.storage import build_stores


@pytest.mark.parametrize("value", ["prod", "staging", "dev", None])
def test_refused_outside_local(
    pg_url: str, monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    monkeypatch.setenv("WORKER_DATABASE_URL", pg_url)  # the Testcontainers login is a superuser
    if value is None:
        monkeypatch.delenv("ENV", raising=False)  # unset ENV counts as non-local
    else:
        monkeypatch.setenv("ENV", value)
    with pytest.raises(RuntimeError, match="BYPASSRLS"):
        build_stores()


def test_local_still_starts(pg_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WORKER_DATABASE_URL", pg_url)
    monkeypatch.setenv("ENV", "local")
    statuses, _ = build_stores()
    assert type(statuses).__name__ == "PgStatusRepo"
