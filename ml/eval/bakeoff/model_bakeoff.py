"""Quarterly model bake-off: N candidates over a golden set -> comparison table + promotion rule.

Offline only (stdlib; synthetic data only). Usage:
    python3 ml/eval/bakeoff/model_bakeoff.py config.json [--out-md r.md] [--out-json r.json]
Candidate kinds: "recorded" (JSONL outputs) and "stub" (echoes gold; plumbing check, NOT a model).
Recorded row: {"doc_id", "fields", "latency_ms", "tokens_in", "tokens_out"}; docs without a row
are scored as total failures by the existing extraction metrics.
"""

import argparse
import json
import math
import sys
from pathlib import Path

# Reuse the extraction metrics rather than re-implementing them.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "extraction"))
from extraction_eval import metrics  # noqa: E402

GATES = ("field_f1", "region_accuracy", "citation_validity")
SAFETY = ("citation_validity",)  # tolerance forced to 0; faithfulness not scored offline yet


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_recorded(path):
    """{doc_id: row}; later rows for the same doc_id win."""
    return {r["doc_id"]: r for r in read_jsonl(path)}


def stub_outputs(gold):
    # shortcut: live API predictors are not implemented, add a "live" kind when budgeted.
    return {d: {"doc_id": d, "fields": g["fields"]} for d, g in gold.items()}


def p95(values):
    """Nearest-rank 95th percentile; None when empty."""
    if not values:
        return None
    s = sorted(values)
    return s[max(math.ceil(0.95 * len(s)) - 1, 0)]


def price_info(price):
    """Return (in, out USD per Mtok, verify flag); every price needs value, source and date."""
    vals, verify = {}, False
    for k in ("in_usd_per_mtok", "out_usd_per_mtok"):
        v = price[k]
        if not (v.get("source") and v.get("date")) or "value" not in v:
            raise ValueError(f"{k}: needs value, source and date")
        vals[k] = v["value"]
        verify = verify or bool(v.get("verify"))
    return vals["in_usd_per_mtok"], vals["out_usd_per_mtok"], verify


def cost_per_doc(rows, price):
    """Mean USD/doc over recorded rows with token counts; None if price or tokens are absent."""
    if not price:
        return None
    pin, pout, _ = price_info(price)
    costs = [
        (r["tokens_in"] * pin + r["tokens_out"] * pout) / 1e6
        for r in rows
        if "tokens_in" in r and "tokens_out" in r
    ]
    return sum(costs) / len(costs) if costs else None


def evaluate(cand, gold, base):
    """Score one candidate -> {id, metrics, cost_per_doc, p95_latency_ms, missing_docs, verify}."""
    if cand["kind"] == "stub":
        out = stub_outputs(gold)
    elif cand["kind"] == "recorded":
        out = load_recorded(base / cand["outputs"])
    else:
        raise ValueError(f"{cand['id']}: unknown kind {cand['kind']!r}")
    rep = metrics.score(gold, out)
    rows = [out[d] for d in gold if d in out]  # extra docs outside the golden set are ignored
    price = cand.get("price")
    return {
        "id": cand["id"],
        "kind": cand["kind"],
        "metrics": {
            "field_f1": rep["overall"]["f1"],
            "region_accuracy": rep["region_accuracy"]["value"],
            "citation_validity": rep["citation_validity"]["value"],
        },
        "cost_per_doc": cost_per_doc(rows, price),
        "p95_latency_ms": p95([r["latency_ms"] for r in rows if "latency_ms" in r]),
        "missing_docs": rep["missing_pred_docs"],
        "price_verify": price_info(price)[2] if price else False,
    }


def decide(champ, chall, tolerance, safety=SAFETY):
    """Promotion rule -> (recommend: bool, reasons). Pure function over two evaluate() results."""
    reasons = []
    for g in tolerance:
        tol = 0.0 if g in safety else tolerance[g]
        if chall["metrics"][g] < champ["metrics"][g] - tol - 1e-12:
            kind = "SAFETY gate" if g in safety else "gate"
            reasons.append(
                f"{kind} {g}: {chall['metrics'][g]:.3f} < champion {champ['metrics'][g]:.3f} - {tol}"
            )
    c, k = champ["cost_per_doc"], chall["cost_per_doc"]
    lat_c, lat_k = champ["p95_latency_ms"], chall["p95_latency_ms"]
    cheaper = c is not None and k is not None and k < c
    faster = lat_c is not None and lat_k is not None and lat_k < lat_c
    if not (cheaper or faster):
        reasons.append("no cost or latency improvement (or unknown)")
    return not reasons, reasons


def run(config_path):
    cfg_path = Path(config_path)
    cfg = json.loads(cfg_path.read_text())
    base = cfg_path.parent
    gold = {r["doc_id"]: r for r in read_jsonl(base / cfg["gold"])}
    results = [evaluate(c, gold, base) for c in cfg["candidates"]]
    by_id = {r["id"]: r for r in results}
    champ = by_id[cfg["champion"]]
    tol = {g: cfg.get("tolerance", {}).get(g, 0.0) for g in GATES}
    for r in results:
        if r is champ:
            r["verdict"], r["reasons"] = "champion", []
        else:
            ok, why = decide(champ, r, tol)
            r["verdict"], r["reasons"] = ("PROMOTE" if ok else "HOLD"), why
    return {
        "golden_docs": len(gold),
        "champion": cfg["champion"],
        "tolerance": tol,
        "results": results,
    }


def to_markdown(rep):
    def f(v, spec):
        return "n/a" if v is None else format(v, spec)

    lines = [
        "# Model bake-off",
        "",
        f"Golden docs: {rep['golden_docs']} | champion: `{rep['champion']}` | tolerance: {rep['tolerance']}",
        "",
        "| Candidate | Field F1 | Region acc | Citation validity | Cost/doc (USD) | p95 latency (ms) | Missing | Verdict |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rep["results"]:
        m = r["metrics"]
        verify = " (VERIFY price)" if r["price_verify"] else ""
        stub = " (stub, not a model)" if r["kind"] == "stub" else ""
        lines.append(
            f"| {r['id']}{stub} | {m['field_f1']:.3f} | {m['region_accuracy']:.3f} | "
            f"{m['citation_validity']:.3f} | {f(r['cost_per_doc'], '.5f')}{verify} | "
            f"{f(r['p95_latency_ms'], '.0f')} | {r['missing_docs']} | {r['verdict']} |"
        )
    held = [r for r in rep["results"] if r["reasons"]]
    if held:
        lines += ["", "## Reasons"]
        lines += [f"- `{r['id']}`: " + "; ".join(r["reasons"]) for r in held]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("config")
    ap.add_argument("--out-md")
    ap.add_argument("--out-json")
    a = ap.parse_args(argv)
    rep = run(a.config)
    md = to_markdown(rep)
    print(md)
    if a.out_md:
        Path(a.out_md).write_text(md, encoding="utf-8")
    if a.out_json:
        Path(a.out_json).write_text(json.dumps(rep, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
