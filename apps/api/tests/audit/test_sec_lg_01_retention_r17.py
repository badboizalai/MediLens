"""SEC-LG-01 / SEC-AR-05: what the repository can prove statically about retention and the job."""

import importlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "apps" / "api" / "src"
THREE_YEARS_DAYS = 3 * 365


def test_no_code_deletes_or_truncates_audit_rows() -> None:
    pat = re.compile(r"(delete\s+from|truncate(\s+table)?|drop\s+table)\s+(only\s+)?audit\.", re.I)
    hits = [str(p) for p in SRC.rglob("*.py") if pat.search(p.read_text())]
    assert hits == []


@pytest.mark.xfail(
    reason="GAP SEC-LG-01: anchor Object Lock default is 400 days (< 3 years); IaC owned by R17-10",
    strict=False,
)
def test_anchor_object_lock_retention_covers_three_years() -> None:
    tf = (ROOT / "infra/terraform/modules/storage/variables.tf").read_text()
    block = re.search(r'variable "audit_anchor_retention_days".*?default\s*=\s*(\d+)', tf, re.S)
    assert block and int(block.group(1)) >= THREE_YEARS_DAYS


def test_runbook_job_entry_point_exists() -> None:
    runbook = (ROOT / "docs/runbooks/audit-integrity.md").read_text()
    module = re.search(r"python -m ([\w.]+)", runbook)
    assert module
    assert callable(importlib.import_module(module.group(1)).main)
