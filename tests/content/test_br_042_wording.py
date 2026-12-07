"""Wording guards for the no-diagnosis / no-dosing / no-prognosis rule (R13-03).

RULES A5 calls it BR-042; business-rules.md splits it: BR-023 (no doses, no medication
changes, no survival prediction), BR-047 (no prognosis statements), BR-042 (illustration only).
Synthetic: scans the repo's own product strings, no patient data.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LINT = ROOT / ".claude/skills/medilens-regulatory-privacy-officer/scripts/claims_lint.py"
# Everything a user can read: UI strings, user guide, support KB, KnowledgeArticles.
PRODUCT_TEXT = ["apps/web/messages", "docs/user-guide", "docs/support", "content/articles"]
# Dose amounts, medication changes and outcome statements, EN + VI. Lab units (mg/dL) are not doses.
FORBIDDEN = re.compile(
    r"\b\d+(\.\d+)?\s?(mg|mcg|µg|iu)\b(?!\s*/)"
    r"|\b(stop|increase|reduce|skip) (taking )?(your )?(medication|medicine|dose)\b"
    r"|\b(ngừng|bỏ|tăng|giảm) (uống )?(thuốc|liều)\b"
    r"|\b(life expectancy|good outlook|poor outlook|\d+[- ]year survival)\b"
    r"|\b(sống thêm|tiên lượng)\b",
    re.IGNORECASE,
)


@pytest.mark.parametrize("folder", PRODUCT_TEXT)
def test_br_042_claims_lint_blocks_nothing(folder):
    r = subprocess.run(
        [sys.executable, str(LINT), str(ROOT / folder)], capture_output=True, text=True
    )
    assert r.returncode == 0 and "BLOCK=0" in r.stdout, r.stdout


def test_br_023_br_047_no_dose_medication_or_outcome_text_in_product_content():
    hits = []
    for folder in PRODUCT_TEXT:
        for p in (ROOT / folder).rglob("*"):
            if p.suffix in {".md", ".json"}:
                for line in p.read_text("utf-8").splitlines():
                    if (
                        "claims-ok" not in line
                    ):  # same escape hatch as claims_lint (a negated mention)
                        hits += [
                            f"{p.relative_to(ROOT)}: {m.group(0)}" for m in FORBIDDEN.finditer(line)
                        ]
    assert hits == []


@pytest.mark.parametrize("prompt", sorted((ROOT / "ml/prompts").glob("*/system.txt")), ids=str)
def test_br_023_br_047_extraction_prompts_forbid_dose_advice_and_prognosis(prompt):
    text = prompt.read_text("utf-8").lower()
    assert "never" in text and "prognosis" in text and "dose" in text, prompt
