"""SEC-ID-09 (partial): an unverified self-registered 'clinician' gains no rights in the API.

No clinician role is honoured anywhere today. These tests fail if code starts to honour one
(a role-gated route, or a clinician literal) before an admin-verified marker exists.
"""

import re
from pathlib import Path

import pytest
from medilens.core.errors import Forbidden
from medilens.modules.admin.api.router import require_admin
from medilens.shared.auth import Principal

SRC = Path(__file__).resolve().parents[2] / "src" / "medilens"
CLINICIAN_CLAIMS = ["clinician", "doctor", "medilens-clinician", "custom:clinician"]


def test_no_source_honours_a_clinician_role() -> None:
    hits = [
        str(p.relative_to(SRC))
        for p in SRC.rglob("*.py")
        if re.search(r"clinician|physician", p.read_text(), re.I)
    ]
    assert hits == [], f"clinician claim honoured without verification marker: {hits}"


def test_only_admin_role_gates_exist() -> None:
    gates = re.compile(r"(?:has_role|require_role)\(((?:\w+\(\)|[^)])*)\)")
    found = {
        (str(p.relative_to(SRC)), m.group(1).strip())
        for p in SRC.rglob("*.py")
        if p.name != "auth.py"
        for m in gates.finditer(p.read_text())
    }
    assert {arg for _, arg in found} <= {"admin_role()"}, found


@pytest.mark.parametrize("claim", CLINICIAN_CLAIMS)
def test_clinician_claim_does_not_grant_admin(claim: str) -> None:
    with pytest.raises(Forbidden):
        require_admin(Principal(sub="self-registered", roles=frozenset({claim})))
