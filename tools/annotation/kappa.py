#!/usr/bin/env python3
"""Cohen's kappa per label type for two annotators: python tools/annotation/kappa.py <file>

Input: CSV with columns item_id,label_type,annotator_a,annotator_b (blank label = not labelled).
Items labelled by only one annotator are reported and excluded. Exit 0 if every label type
reaches the target (0.8, annotation guide section 7), else 1.
"""

import argparse
import csv
import sys
from collections import Counter

TARGET = 0.8


def kappa(pairs):
    """Return (n, p_o, p_e, kappa); kappa is None when p_e == 1 (undefined)."""
    n = len(pairs)
    if n == 0:
        return 0, None, None, None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in ca) / n**2
    # p_e == 1: both always use one identical label; (po-pe)/(1-pe) is 0/0.
    return n, po, pe, None if pe == 1 else (po - pe) / (1 - pe)


def analyse(rows, target=TARGET):
    types = {}
    for r in rows:
        t = types.setdefault(r["label_type"], {"pairs": [], "single": []})
        a, b = r["annotator_a"].strip(), r["annotator_b"].strip()
        if a and b:
            t["pairs"].append((a, b))
        elif a or b:
            t["single"].append(r["item_id"])
    out = {}
    for name, t in sorted(types.items()):
        n, po, pe, k = kappa(t["pairs"])
        # Degenerate / empty types are never a pass: no evidence of agreement beyond chance.
        out[name] = {
            "n": n,
            "p_o": po,
            "p_e": pe,
            "kappa": k,
            "degenerate": n > 0 and k is None,
            "pass": k is not None and k >= target,
            "single_labelled": t["single"],
            "confusion": dict(Counter(t["pairs"])),
        }
    return {"types": out, "pass": bool(out) and all(v["pass"] for v in out.values())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--target", type=float, default=TARGET)
    args = ap.parse_args(argv)
    with open(args.file, newline="", encoding="utf-8") as fh:
        res = analyse(list(csv.DictReader(fh)), args.target)
    for name, v in res["types"].items():
        if v["degenerate"]:
            ks = "undefined (p_e = 1, single label used; not a pass)"
        elif v["kappa"] is None:
            ks = "n/a (no double-labelled items)"
        else:
            ks = f"{v['kappa']:.3f}"
        print(f"## {name}: n={v['n']} kappa={ks} -> {'PASS' if v['pass'] else 'FAIL'}")
        if v["n"]:
            print(f"observed={v['p_o']:.3f} expected={v['p_e']:.3f}")
        if v["single_labelled"]:
            print(f"excluded (only one annotator): {', '.join(v['single_labelled'])}")
        for (a, b), c in sorted(v["confusion"].items()):
            print(f"  A={a} B={b}: {c}")
    print(f"OVERALL (target {args.target}): {'PASS' if res['pass'] else 'FAIL'}")
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
