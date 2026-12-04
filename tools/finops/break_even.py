"""Self-host vs API monthly cost and break-even docs/month (stdlib only).

Usage: python3 tools/finops/break_even.py [inputs.json]
Model: API = docs * per-doc token cost. Self-host = fixed + docs * variable, where
fixed = ops + GPU idle/warm hours, variable = GPU seconds per doc / utilisation.
"""

import json
import sys
from pathlib import Path

HOURS_PER_MONTH = 730
DEFAULT_INPUTS = Path(__file__).with_name("inputs.json")


def load_inputs(path):
    """Return (params, names flagged verify). Every number must carry source and date."""
    raw = json.loads(Path(path).read_text())
    params, verify = {}, []
    for k, v in raw.items():
        if k.startswith("_"):
            continue
        if not (v.get("source") and v.get("date")) or "value" not in v:
            raise ValueError(f"{k}: needs value, source and date")
        params[k] = v["value"]
        if v.get("verify"):
            verify.append(k)
    return params, verify


def api_per_doc(p):
    return (
        p["tokens_in_per_doc"] * p["api_in_usd_per_mtok"]
        + p["tokens_out_per_doc"] * p["api_out_usd_per_mtok"]
    ) / 1e6


def api_monthly(p, docs):
    return docs * api_per_doc(p)


def _fixed(p):
    return p["ops_usd_per_month"] + p["gpu_usd_per_hour"] * p["idle_hours_per_month"]


def _variable(p):
    return p["gpu_usd_per_hour"] * p["gpu_seconds_per_doc"] / 3600 / p["utilisation"]


def self_host_monthly(p, docs):
    return _fixed(p) + docs * _variable(p)


def break_even_docs(p):
    """Docs/month where costs are equal; None if self-host never gets cheaper."""
    gap = api_per_doc(p) - _variable(p)
    return None if gap <= 0 else _fixed(p) / gap


def capacity_docs(p):
    """Docs/month one always-on GPU can serve (beyond this, a second GPU adds fixed cost)."""
    return HOURS_PER_MONTH * 3600 * p["utilisation"] / p["gpu_seconds_per_doc"]


def report(p, verify):
    be = break_even_docs(p)
    lines = ["docs/month   API USD   self-host USD   cheaper"]
    for d in (100, 1_000, 10_000, 100_000, 1_000_000):
        a, s = api_monthly(p, d), self_host_monthly(p, d)
        lines.append(f"{d:>10,} {a:>9.2f} {s:>15.2f}   {'API' if a <= s else 'self-host'}")
    lines.append(
        f"API per doc: {api_per_doc(p):.5f} USD; self-host variable per doc: "
        f"{_variable(p):.5f} USD; fixed per month: {_fixed(p):.2f} USD"
    )
    if be is None:
        lines.append("Break-even: NEVER (self-host variable cost >= API cost per doc)")
    else:
        cap = capacity_docs(p)
        note = "" if be <= cap else f" (EXCEEDS one-GPU capacity {cap:,.0f}; add GPU fixed cost)"
        lines.append(f"Break-even: {be:,.0f} docs/month{note}")
    if verify:
        lines.append("VERIFY before use (placeholder inputs): " + ", ".join(verify))
    return "\n".join(lines)


if __name__ == "__main__":
    params, to_verify = load_inputs(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUTS)
    print(report(params, to_verify))
