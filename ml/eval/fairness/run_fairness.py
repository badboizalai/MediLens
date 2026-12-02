"""Per-stratum bias check (S14-T134): mapper region accuracy by Unit x noise x lang on golden-v2.

Reuses `items` from ml/eval/anatomy/run_eval_v2.py (gold quote -> rules `map_region`; perfect OCR and
extraction) and `calibration` from the extraction harness. ECE needs model predictions, none exist
(no Bedrock), so it is reported n/m. Deterministic: no RNG, fixed input files.

Usage: uv run --project apps/worker python ml/eval/fairness/run_fairness.py
"""

from __future__ import annotations

import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps" / "worker" / "src"))
sys.path.insert(0, str(ROOT / "ml" / "eval" / "anatomy"))
sys.path.insert(0, str(ROOT / "ml" / "eval" / "extraction"))

from extraction_eval.metrics import calibration  # noqa: E402,F401  (ECE once predictions exist)
from medilens_worker.anatomy import map_region  # noqa: E402
from run_eval_v2 import items  # noqa: E402

THRESHOLD_PP = 5.0  # max accuracy gap between strata, percentage points
MIN_N = 30  # plan section 14: >= 30 samples per group to reveal bias


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for k successes in n trials."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def max_gap(cells: dict[str, tuple[int, int]], min_n: int = MIN_N):
    """Largest accuracy gap (pp) among cells with n >= min_n -> (gap, best, worst); None if < 2."""
    acc = {k: 100 * c / t for k, (c, t) in cells.items() if t >= min_n}
    if len(acc) < 2:
        return None
    best, worst = max(acc, key=acc.get), min(acc, key=acc.get)
    return acc[best] - acc[worst], best, worst


def collect():
    """{dimension: {cell: [correct, total]}}; dimensions: unit, lang, noise, unit x lang x noise."""
    dims = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for _doc, unit, s, _kind, text, gold in items():
        ok = map_region(text, unit)[0] == gold
        for dim, cell in (
            ("unit", unit),
            ("lang", s["lang"]),
            ("noise", s["noise"]),
            ("unit x lang x noise", f"{unit}/{s['lang']}/{s['noise']}"),
        ):
            dims[dim][cell][0] += ok
            dims[dim][cell][1] += 1
    return dims


def main() -> None:
    print(f"threshold: max gap <= {THRESHOLD_PP} pp, cells with n >= {MIN_N}\n")
    for dim, cells in collect().items():
        print(f"{dim}\n| cell | n | accuracy | 95% Wilson CI |\n|---|---|---|---|")
        for k, (c, t) in sorted(cells.items()):
            lo, hi = wilson(c, t)
            print(f"| {k} | {t} | {c / t:.3f} | [{lo:.3f}, {hi:.3f}] |")
        g = max_gap({k: tuple(v) for k, v in cells.items()})
        if g:
            verdict = "PASS" if g[0] <= THRESHOLD_PP else "FAIL"
            print(f"max gap {g[0]:.2f} pp ({g[1]} vs {g[2]}) -> {verdict}\n")
    print("ECE per stratum: n/m (no model predictions)")


if __name__ == "__main__":
    main()
