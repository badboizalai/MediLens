#!/usr/bin/env python3
"""Fail if an alarm in the observability module links a runbook that does not exist (NFR-13)."""

import re
import sys
from pathlib import Path

MODULE = "infra/terraform/modules/observability"


def missing_runbooks(root: Path) -> list[str]:
    text = "".join(p.read_text() for p in (root / MODULE).glob("*.tf"))
    found = set(re.findall(r'runbook\s*=\s*"(docs/runbooks/[\w-]+\.md)"', text))
    return sorted(p for p in found if not (root / p).is_file()) or (
        [] if found else ["<no runbooks declared>"]
    )


if __name__ == "__main__":
    bad = missing_runbooks(Path(__file__).resolve().parent.parent)
    for b in bad:
        print(f"missing runbook: {b}")
    sys.exit(1 if bad else 0)
