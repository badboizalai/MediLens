#!/usr/bin/env python3
"""QA for a donation dataset version (S18-T176): seeded sample for manual review + residual-PHI scan.

The scan uses its own patterns, not the AI-gateway redactor's, so it is a second check on the redactor.
build_version.py imports PATTERNS and DATE_PATTERNS from here, so builder and scan never drift apart.
It reports record index and label only, never the matched text. Exit 1 on any hit.

Usage: sample_check.py --in v.jsonl --seed 42 [--n 20] [--names names.txt] [--sample-out s.jsonl]
"""

import argparse
import json
import math
import random
import re
import sys
from pathlib import Path

# Group 1 of each date pattern is the year: the builder keeps it, the scan flags the whole date.
DATE_PATTERNS = [
    re.compile(r"(?<!\d)(\d{4})[/.-]\d{1,2}[/.-]\d{1,2}(?!\d)"),  # 2024-03-12, 2024/03/12
    re.compile(r"(?<!\d)\d{1,2}[/.-]\d{1,2}[/.-](\d{4}|\d{2})(?!\d)"),  # 12/03/2024, 12.3.24
    re.compile(
        r"(?i)\bngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+(\d{4})\b"
    ),  # ngày 12 tháng 3 năm 2024
]
PHONE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.-]?\d){8,10}(?!\d)")
PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("ID", re.compile(r"(?<!\d)(?:\d{12}|\d{9})(?!\d)|\b[A-Z]{2}\d{13}\b")),
    ("PHONE", PHONE),
    *(("DATE", pat) for pat in DATE_PATTERNS),
]
_SKIP = {"pid", "rid"}  # HMAC hex digests: digit runs would be false hits


def draw_sample(rows: list, n: int, seed: int) -> list:
    return random.Random(seed).sample(rows, min(n, len(rows)))  # noqa: S311 - reproducible QA sample, not crypto


def scan(rows: list[dict], names: list[str]) -> list[tuple[int, str]]:
    hits = []
    folded = [n.casefold() for n in names if n.strip()]
    for i, row in enumerate(rows):
        text = " ".join(str(v) for k, v in row.items() if k not in _SKIP and v is not None)
        labels = {label for label, pat in PATTERNS if pat.search(text)}
        if any(n in text.casefold() for n in folded):
            labels.add("NAME")
        hits += [(i, label) for label in sorted(labels)]
    return hits


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--in", dest="src", required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--n", type=int, help="sample size (default: 5%% of records, min 20)")
    p.add_argument("--names", help="file of names to look for, one per line")
    p.add_argument("--sample-out")
    a = p.parse_args(argv)
    rows = [json.loads(x) for x in Path(a.src).read_text(encoding="utf-8").splitlines() if x]
    names = Path(a.names).read_text(encoding="utf-8").splitlines() if a.names else []
    n = a.n or max(20, math.ceil(0.05 * len(rows)))
    if a.sample_out:
        sample = draw_sample(rows, n, a.seed)
        Path(a.sample_out).write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sample), encoding="utf-8"
        )
    hits = scan(rows, names)
    for i, label in hits:
        print(f"record {i}: residual {label}")
    print(
        f"{len(rows)} records scanned, sample n={min(n, len(rows))} seed={a.seed}, {len(hits)} hit(s)"
    )
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
