import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))  # importlib mode: make synthetic_ct importable


@pytest.fixture(autouse=True)
def _ct_on(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")
    monkeypatch.delenv("WORKER_REQUIRE_MALWARE_SCAN", raising=False)
