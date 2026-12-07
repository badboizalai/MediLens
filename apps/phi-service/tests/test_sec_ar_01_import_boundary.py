"""R17-06 SEC-AR-01 (code level): the PHI store is reachable only over HTTP, never by import.

Source trees only; tests may import medilens_phi (e.g. api/tests/integration/test_dsr_full_delete.py).
"""

import re
from pathlib import Path

APPS = Path(__file__).resolve().parents[2]
ROOT = APPS.parent
OTHERS = [
    p for p in (*APPS.glob("*/src"), *ROOT.glob("packages/*/src")) if "phi-service" not in p.parts
]
PHI_REF = re.compile(r"^\s*(?:from|import)\s+medilens_phi\b", re.M)
# any first-party package of another app
FOREIGN = re.compile(
    r"^\s*(?:from|import)\s+(?:medilens|medilens_worker|medilens_ai_gateway)\b", re.M
)


def test_no_other_app_source_imports_the_phi_store():
    assert len(OTHERS) >= 3  # parser sanity: api, worker, ai-gateway src dirs found
    hits = [str(f) for d in OTHERS for f in d.rglob("*.py") if PHI_REF.search(f.read_text())]
    assert hits == []


def test_no_other_app_declares_a_dependency_on_the_phi_package():
    for pp in (*APPS.glob("*/pyproject.toml"), ROOT / "pyproject.toml"):
        if "phi-service" in pp.parts:
            continue
        text = pp.read_text().replace("apps/phi-service", "")  # workspace member list
        assert "medilens_phi" not in text and "medilens-phi" not in text, pp


def test_phi_service_imports_no_other_app():
    files = list((APPS / "phi-service" / "src").rglob("*.py"))
    assert files
    assert [str(f) for f in files if FOREIGN.search(f.read_text())] == []
