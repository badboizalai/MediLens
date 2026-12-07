import pytest

from tests.db.conftest import alembic_cfg, migrated_url, pg_url  # noqa: F401


@pytest.fixture(autouse=True)
def _salt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MARTS_PSEUDO_SALT", "test-salt")  # synthetic
