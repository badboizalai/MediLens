import pytest


@pytest.fixture(autouse=True)
def _ct_on(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")
