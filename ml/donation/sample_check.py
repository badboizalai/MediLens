#!/usr/bin/env python3
"""QA for a donation dataset version (S18-T176): seeded sample for manual review + residual-PHI scan.

The scan uses its own patterns, not the AI-gateway redactor's, so it is a second check on the redactor.
build_version.py imports PATTERNS and DATE_PATTERNS from here, so builder and scan never drift apart.
It reports record index and label only, never the matched text. Exit 1 on any hit.

A names list is mandatory (V15-03): --names FILE, or --no-names "<reason>" recorded in the output.
Usage: sample_check.py --in v.jsonl --seed 42 --names names.txt [--n 20] [--sample-out s.jsonl]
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
    re.compile(
        r"(?<!\d)(19\d\d|20\d\d|2100)(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])(?!\d)"
    ),  # 20240312
]
PHONE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.-]?\d){8,10}(?!\d)")
PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("ID", re.compile(r"(?<!\d)\d{9,}(?!\d)|\b[A-Z]{2}\d{13}\b")),  # 9+ digits: CCCD, CMND, phone
    ("PHONE", PHONE),
    *(("DATE", pat) for pat in DATE_PATTERNS),
]
_SKIP = {"pid", "rid"}  # HMAC hex digests: digit runs would be false hits


def draw_sample(rows: list, n: int, seed: int) -> list:
    return random.Random(seed).sample(rows, min(n, len(rows)))  # noqa: S311 - reproducible QA sample, not crypto


def _text(row: dict) -> str:
    return " ".join(str(v) for k, v in row.items() if k not in _SKIP and v is not None)


def scan(rows: list[dict], names: list[str]) -> list[tuple[int, str]]:
    hits = []
    folded = [n.casefold() for n in names if n.strip()]
    for i, row in enumerate(rows):
        text = _text(row)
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
    names_src = p.add_mutually_exclusive_group(required=True)
    names_src.add_argument("--names", help="file of donor names to look for, one per line")
    names_src.add_argument("--no-names", metavar="REASON", help="why no names list exists")
    p.add_argument("--sample-out")
    a = p.parse_args(argv)
    if a.no_names is not None and not a.no_names.strip():
        p.error("--no-names needs a reason")
    rows = [json.loads(x) for x in Path(a.src).read_text(encoding="utf-8").splitlines() if x]
    names = []
    if a.names:
        names = [x.strip() for x in Path(a.names).read_text(encoding="utf-8").splitlines()]
        names = [x for x in names if x]
        if not names:
            p.error("--names file is empty; use --no-names <reason> instead")
    n = a.n or max(20, math.ceil(0.05 * len(rows)))
    if a.sample_out:
        sample = draw_sample(rows, n, a.seed)
        Path(a.sample_out).write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sample), encoding="utf-8"
        )
    hits = scan(rows, names)
    for i, label in hits:
        print(f"record {i}: residual {label}")
    if a.no_names:
        print(f"name_recall=n/a (no names list: {a.no_names.strip()})")
    else:
        blob = " ".join(_text(r) for r in rows).casefold()
        absent = sum(n.casefold() not in blob for n in names)
        print(f"name_recall={absent / len(names):.2f} ({absent}/{len(names)} names absent)")
    print(
        f"{len(rows)} records scanned, sample n={min(n, len(rows))} seed={a.seed}, {len(hits)} hit(s)"
    )
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
