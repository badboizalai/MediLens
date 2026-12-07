"""Paired document-level bootstrap of CER (micro-averaged) between two runs of the same pages.

    python -m bakeoff.bootstrap base.json alt.json [--seed 20261207] [--n 1000]

Resamples doc_ids with replacement (all pages of a doc move together, same draw for both runs),
reports per subset the CER of each run and of alt - base, each with a 95% percentile interval.
"""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

KEYS = ("lang", "unit", "quality", "variant")


def _subsets(rows: list[dict]) -> dict[str, list[dict]]:
    out = {"overall": rows}
    for k in KEYS:
        for v in sorted({r[k] for r in rows}):
            out[f"{k}={v}"] = [r for r in rows if r[k] == v]
    return out


def _cer(rows: list[dict]) -> float:
    n = sum(r["chars"] for r in rows)
    return sum(r["edits"] for r in rows) / n if n else float("nan")


def _ci(xs: list[float]) -> tuple[float, float]:
    s = sorted(x for x in xs if x == x)
    return s[int(0.025 * (len(s) - 1))], s[round(0.975 * (len(s) - 1))]


def _pct(point: float, draws: list[float]) -> tuple[float, float, float]:
    lo, hi = _ci(draws)
    return 100 * point, 100 * lo, 100 * hi


def paired_bootstrap(
    base: list[dict], alt: list[dict], n: int = 1000, seed: int = 20261207
) -> dict:
    """{subset: {n_docs, n_pages, base, alt, diff}}, each (point, lo, hi) in CER percent."""

    def key(r):
        return (r["doc_id"], r["variant"])

    a = {key(r): r for r in alt}
    assert {key(r) for r in base} == set(a), "runs must cover the same pages"
    rng = random.Random(seed)  # noqa: S311 (seeded resampling, not crypto)
    res = {}
    for name, rows in _subsets(base).items():
        by_doc: dict[str, list] = defaultdict(list)
        for r in rows:
            by_doc[r["doc_id"]].append((r, a[key(r)]))
        docs = list(by_doc)
        bs, als = [], []
        for _ in range(n):
            pick = [p for d in rng.choices(docs, k=len(docs)) for p in by_doc[d]]
            bs.append(_cer([p[0] for p in pick]))
            als.append(_cer([p[1] for p in pick]))
        pb, pa = _cer(rows), _cer([a[key(r)] for r in rows])
        res[name] = {
            "n_docs": len(docs),
            "n_pages": len(rows),
            "base": _pct(pb, bs),
            "alt": _pct(pa, als),
            "diff": _pct(pa - pb, [y - x for x, y in zip(bs, als, strict=True)]),
        }
    return res


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path)
    ap.add_argument("alt", type=Path)
    ap.add_argument("--seed", type=int, default=20261207)
    ap.add_argument("--n", type=int, default=1000)
    a = ap.parse_args(argv)

    def rows(p: Path) -> list[dict]:
        return json.loads(p.read_text(encoding="utf-8"))["results"][0]["rows"]

    def c(t) -> str:
        return f"{t[0]:.2f} [{t[1]:.2f}, {t[2]:.2f}]"

    print("| subset | docs/pages | base CER [95% CI] | alt CER [95% CI] | alt - base [95% CI] |")
    print("| --- | --- | --- | --- | --- |")
    for k, v in paired_bootstrap(rows(a.base), rows(a.alt), a.n, a.seed).items():
        cells = (k, f"{v['n_docs']}/{v['n_pages']}", c(v["base"]), c(v["alt"]), c(v["diff"]))
        print("| " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
