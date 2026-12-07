"""Offline replay of the worker's gated unclip (R16-10, R17-18) from two finished runs.

    python -m bakeoff.gate_sim base-1.5.json alt-2.0.json ../golden-v1 out.json [--min-residual T]

Unclip only changes the detector, so a page's gated result is exactly its 1.5 row or its 2.0 row.
Each page is routed by the real `unclip_ratio(quality_score, True, residual)`; `--min-residual 0`
replays the R16-10 gate (blur/exposure only). Feed `out.json` to `bakeoff.bootstrap` with the 1.5 run.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WORKER_SRC = Path(__file__).resolve().parents[4] / "apps" / "worker" / "src"


def gate_rows(
    base: list[dict], alt: list[dict], golden: Path, min_residual: float | None
) -> list[dict]:
    sys.path.insert(0, str(WORKER_SRC))
    import cv2  # noqa: PLC0415
    from medilens_worker.ocr import gate  # noqa: PLC0415
    from medilens_worker.ocr.preprocess import measure  # noqa: PLC0415

    if min_residual is not None:
        gate.MIN_RESIDUAL = min_residual
    alt_by = {(r["doc_id"], r["variant"]): r for r in alt}
    out = []
    for r in base:
        k = (r["doc_id"], r["variant"])
        m = measure(cv2.imread(str(golden / "images" / f"{k[0]}_{k[1]}.jpg")))
        use_alt = gate.unclip_ratio(gate.quality_score(m), True, m.residual) == gate.UNCLIP_CLEAN
        out.append(alt_by[k] if use_alt else r)
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path)
    ap.add_argument("alt", type=Path)
    ap.add_argument("golden", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--min-residual", type=float, default=None)
    a = ap.parse_args(argv)
    rows = lambda p: json.loads(p.read_text(encoding="utf-8"))["results"][0]["rows"]  # noqa: E731
    gated = gate_rows(rows(a.base), rows(a.alt), a.golden, a.min_residual)
    a.out.write_text(json.dumps({"results": [{"engine": "vietocr-gated", "rows": gated}]}))


if __name__ == "__main__":
    main()
