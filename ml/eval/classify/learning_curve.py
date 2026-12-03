"""Learning curve for a trainable page-classifier baseline on synthetic text pages (S20-T195).

The production classifier (`medilens_worker.classify.rules`) is rule-based: nothing in it learns
from data. To measure what scales with data we train a tiny multinomial Naive Bayes (stdlib only,
unigram tokens of the diacritics-stripped text) on stratified fractions of the synthetic `dev`
split and score it on the fixed `test` split. This is a proxy, not the shipped classifier.

Usage: python ml/eval/classify/learning_curve.py [--out table.md]
The self-check (determinism, stratification, metric sanity) runs on every invocation.
"""

from __future__ import annotations

import argparse
import math
import random
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "ml" / "datasets" / "synth"))
sys.path.insert(0, str(ROOT / "apps" / "worker" / "src"))

from medilens_worker.classify.rules import normalize  # noqa: E402
from synth_gen.pages import TYPES, generate_pages  # noqa: E402

DATA_SEED = 20261023  # same page set as run_eval.py
SUBSET_SEEDS = [1, 2, 3, 4, 5]
FRACTIONS = [0.10, 0.25, 0.50, 1.00]


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalize(text))


def load():
    pages = generate_pages(DATA_SEED)
    return tuple(
        [(tokens(p["text"]), p["label"]) for p in pages if p["split"] == s] for s in ("dev", "test")
    )


def subset(train, frac: float, seed: int):
    """Stratified: round(frac * n_c) pages per class (min 1), seeded."""
    rng = random.Random(seed)  # noqa: S311 - seeded sampling, not crypto
    out = []
    for t in TYPES:
        rows = [r for r in train if r[1] == t]
        out += rng.sample(rows, max(1, round(frac * len(rows))))
    return out


def fit_predict(train, test) -> list[str]:
    counts = {t: Counter() for t in TYPES}
    docs = Counter(y for _, y in train)
    for toks, y in train:
        counts[y].update(toks)
    vocab = {w for c in counts.values() for w in c}
    preds = []
    for toks, _ in test:
        best, best_lp = TYPES[0], -math.inf
        for t in TYPES:
            total = sum(counts[t].values()) + len(vocab) + 1
            lp = math.log(docs[t] / len(train)) + sum(
                math.log((counts[t][w] + 1) / total) for w in toks if w in vocab
            )
            if lp > best_lp:
                best, best_lp = t, lp
        preds.append(best)
    return preds


def scores(y_true: list[str], y_pred: list[str]) -> tuple[float, float]:
    """(macro-F1, accuracy); same definition as run_eval.prf."""
    f1s = []
    for t in TYPES:
        tp = sum(a == t and b == t for a, b in zip(y_true, y_pred, strict=True))
        fp = sum(a != t and b == t for a, b in zip(y_true, y_pred, strict=True))
        fn = sum(a == t and b != t for a, b in zip(y_true, y_pred, strict=True))
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * p * r / (p + r) if p + r else 0.0)
    acc = sum(a == b for a, b in zip(y_true, y_pred, strict=True)) / len(y_true)
    return sum(f1s) / len(f1s), acc


def curve() -> list[dict]:
    train, test = load()
    y = [lab for _, lab in test]
    rows = []
    for frac in FRACTIONS:
        f1s, accs, n = [], [], 0
        for seed in SUBSET_SEEDS:
            sub = subset(train, frac, seed)
            n = len(sub)
            f1, acc = scores(y, fit_predict(sub, test))
            f1s.append(f1)
            accs.append(acc)
        rows.append({"frac": frac, "n": n, "f1": f1s, "acc": accs})
    return rows


def self_check() -> None:
    train, test = load()
    assert len(train) == len(test) == 180
    for frac in FRACTIONS:
        s = subset(train, frac, 1)
        assert subset(train, frac, 1) == s  # deterministic
        per_class = Counter(r[1] for r in s)
        assert set(per_class.values()) == {max(1, round(frac * 20))}  # stratified
    assert scores(TYPES, TYPES) == (1.0, 1.0)
    assert curve() == curve()


def fmt(xs: list[float]) -> str:
    return f"{statistics.mean(xs):.3f} ± {statistics.pstdev(xs):.3f}"


def table(rows: list[dict]) -> str:
    out = [
        "| train fraction | train pages | macro-F1 mean ± sd | accuracy mean ± sd | worst-seed macro-F1 |",
        "|---|---|---|---|---|",
    ]
    out += [
        f"| {r['frac']:.0%} | {r['n']} | {fmt(r['f1'])} | {fmt(r['acc'])} | {min(r['f1']):.3f} |"
        for r in rows
    ]
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    self_check()
    text = table(curve())
    if a.out:
        a.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    print("self-check ok")
