"""Weekly AI drift job: compare current-week aggregates to a baseline window.

Input: JSON export of aggregates (see README). Output: markdown report; exit 1 if any alert.
Only numbers and fixed signal names are rendered, never category labels or free text.
"""

import argparse
import json
import math
import sys
from pathlib import Path

# Thresholds (named; tune from the first 4 real weeks, see docs/mlops/drift.md).
PSI_ALERT = 0.2  # industry rule of thumb: <0.1 stable, 0.1-0.2 watch, >0.2 shifted
PSI_EPS = 1e-4  # floor for empty/new categories so ln() stays finite
THRESHOLDS = {  # max absolute change vs baseline before alerting
    "escalation_rate_tier_s": 0.10,  # S->M share; +10pt doubles cost on the cheap tier
    "escalation_rate_tier_m": 0.05,  # M->L share; L is the costly tier
    "mean_confidence": 0.05,  # cascade thresholds sit near 0.8; 5pt moves many docs across
    "schema_failure_rate": 0.02,  # baseline ~1%; 2pt means the prompt/model broke JSON output
    "user_correction_rate": 0.05,  # reviewers fixing more fields = extraction quality loss
}
TOKENS_REL = 0.25  # tokens/doc relative change (prompt bloat or retry loops)
DISTRIBUTIONS = ("page_class", "region_code")


def psi(base, cur):
    """Population stability index over category counts; unseen categories get PSI_EPS."""
    bt, ct = sum(base.values()), sum(cur.values())
    if bt <= 0 or ct <= 0:
        raise ValueError("empty distribution")
    total = 0.0
    for k in set(base) | set(cur):
        p = max(base.get(k, 0) / bt, PSI_EPS)
        q = max(cur.get(k, 0) / ct, PSI_EPS)
        total += (q - p) * math.log(q / p)
    return total


def _alert(sig, reason, base=None, cur=None, limit=None):
    return {"signal": sig, "reason": reason, "base": base, "cur": cur, "limit": limit}


def evaluate(base, cur):
    alerts = []
    for sig, limit in THRESHOLDS.items():
        b, c = base["rates"].get(sig), cur["rates"].get(sig)
        if b is None or c is None:
            alerts.append(_alert(sig, "missing"))
        elif abs(c - b) > limit:
            alerts.append(_alert(sig, "delta", b, c, limit))
    b, c = base["rates"].get("tokens_per_doc"), cur["rates"].get("tokens_per_doc")
    if not b or c is None:
        alerts.append(_alert("tokens_per_doc", "missing"))
    elif abs(c - b) / b > TOKENS_REL:
        alerts.append(_alert("tokens_per_doc", "delta", b, c, TOKENS_REL))
    for name in DISTRIBUTIONS:
        try:
            v = psi(base["distributions"][name], cur["distributions"][name])
        except (KeyError, ValueError):
            alerts.append(_alert(f"psi_{name}", "missing"))
            continue
        if v > PSI_ALERT:
            alerts.append(_alert(f"psi_{name}", "psi", None, v, PSI_ALERT))
    return alerts


def _fmt(x):
    return "-" if x is None else f"{x:.3f}"


def render(base, cur, alerts):
    lines = [
        "# Weekly AI drift report",
        "",
        f"Baseline `{base.get('window')}` vs current `{cur.get('window')}` "
        f"(docs {base.get('docs')} / {cur.get('docs')}).",
        "",
        f"Status: {'ALERT' if alerts else 'OK'}",
        "",
        "| signal | reason | baseline | current | limit |",
        "| --- | --- | --- | --- | --- |",
    ]
    for a in alerts:
        row = [a["signal"], a["reason"], *(_fmt(a[k]) for k in ("base", "cur", "limit"))]
        lines.append("| " + " | ".join(row) + " |")
    if not alerts:
        lines.append("| none | | | | |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path, help="JSON with baseline and current aggregates")
    ap.add_argument("--out", type=Path, help="write markdown report here (default stdout)")
    a = ap.parse_args(argv)
    data = json.loads(a.input.read_text())
    alerts = evaluate(data["baseline"], data["current"])
    report = render(data["baseline"], data["current"], alerts)
    if a.out:
        a.out.write_text(report)
    else:
        sys.stdout.write(report)
    return 1 if alerts else 0


if __name__ == "__main__":
    sys.exit(main())
