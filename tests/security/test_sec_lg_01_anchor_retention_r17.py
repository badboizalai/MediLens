"""SEC-LG-01 (R17-12): audit anchor Object Lock retention must cover the 3-year audit retention rule."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STORAGE = ROOT / "infra/terraform/modules/storage"
MIN_DAYS = 1095
VAR = re.compile(r'variable "audit_anchor_retention_days" \{(.*?)\n\}', re.S)


def _block() -> str:
    m = VAR.search((STORAGE / "variables.tf").read_text())
    assert m, "audit_anchor_retention_days variable missing"
    return m.group(1)


def test_default_retention_at_least_three_years():
    d = re.search(r"default\s*=\s*(\d+)", _block())
    assert d and int(d.group(1)) >= MIN_DAYS


def test_validation_rejects_below_three_years():
    b = _block()
    assert "validation" in b and re.search(r">=\s*1095", b)


def test_no_env_overrides_below_minimum():
    for f in (ROOT / "infra/terraform/envs").rglob("*.tf*"):
        for m in re.finditer(r"audit_anchor_retention_days\s*=\s*(\d+)", f.read_text()):
            assert int(m.group(1)) >= MIN_DAYS, f


def test_compliance_mode_kept():
    assert 'mode = "COMPLIANCE"' in (STORAGE / "main.tf").read_text()
