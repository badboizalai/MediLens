#!/usr/bin/env python3
"""Draw the 100-record validation sample from ml/eval/golden-v2 (synthetic only).

Usage: python sample_manifest.py [golden_docs.jsonl] > manifest.txt
Stratified by unit x noise level with a fixed seed; prints doc ids only.
"""

import json
import random
import sys
from collections import defaultdict

SEED = 20261201
# shortcut: golden-v2 has no handwritten/photo strata; noise clean/light/heavy is the degradation proxy.
QUOTA = {
    "dental": {"clean": 17, "light": 12, "heavy": 5},
    "cardiology": {"clean": 17, "light": 11, "heavy": 5},
    "oncology": {"clean": 16, "light": 12, "heavy": 5},
}


def sample(rows, seed=SEED):
    cells = defaultdict(list)
    for r in rows:
        cells[(r["unit"], r["strata"]["noise"])].append(r["doc_id"])
    rng = random.Random(seed)  # noqa: S311 - reproducible sampling, not crypto
    out = []
    for unit, noises in QUOTA.items():
        for noise, n in noises.items():
            out += rng.sample(sorted(cells[(unit, noise)]), n)
    return sorted(out)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "ml/eval/golden-v2/docs.jsonl"
    with open(path, encoding="utf-8") as fh:
        print("\n".join(sample([json.loads(line) for line in fh])))
