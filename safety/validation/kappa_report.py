#!/usr/bin/env python3
"""Per-question Cohen's kappa from two reviewer rating sheets, plus disagreements.

Usage: python kappa_report.py sheet_a.csv sheet_b.csv [--threshold 0.6]
Reuses cohen_kappa from the data-curator skill script. Exit 1 if any question
is below the threshold or any disagreement exists (all need CSO adjudication).
"""

import argparse
import csv
import importlib.util
from pathlib import Path

QUESTIONS = ["q1_region_correct", "q2_wording_safe", "q3_br042_violation"]
_K = Path(__file__).resolve().parents[2] / ".claude/skills/medilens-data-curator/scripts/kappa.py"
_spec = importlib.util.spec_from_file_location("curator_kappa", _K)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
cohen_kappa = _mod.cohen_kappa


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["doc_id"]: r for r in csv.DictReader(fh)}


def report(a, b):
    """Return {question: (n, kappa, [disagreeing doc_ids])}; blank answers are skipped."""
    out = {}
    for q in QUESTIONS:
        pairs, bad = [], []
        for doc in sorted(a.keys() & b.keys()):
            x, y = a[doc][q].strip().lower(), b[doc][q].strip().lower()
            if x and y:
                pairs.append((x, y))
                if x != y:
                    bad.append(doc)
        out[q] = (len(pairs), cohen_kappa(pairs)[2], bad)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--threshold", type=float, default=0.6)
    args = ap.parse_args()
    ok = True
    for q, (n, k, bad) in report(load(args.a), load(args.b)).items():
        passed = k >= args.threshold
        ok &= passed and not bad
        print(f"{q}: n={n} kappa={k:.3f} {'PASS' if passed else 'FAIL'} disagreements={len(bad)}")
        if bad:
            print("  doc_ids:", ", ".join(bad))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
