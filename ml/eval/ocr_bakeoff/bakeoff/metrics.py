"""CER and aggregation. CER = (S + D + I) / N chars, micro-averaged, NFC-normalised."""

from __future__ import annotations

import unicodedata
from collections import defaultdict


def normalize(text: str) -> str:
    """NFC + collapse all whitespace (OCR line breaks are not recognition errors)."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer_counts(ref: str, pred: str) -> tuple[int, int]:
    """Returns (edit distance, reference chars) after normalisation."""
    r, p = normalize(ref), normalize(pred)
    return levenshtein(r, p), len(r)


def wer_counts(ref: str, pred: str) -> tuple[int, int]:
    """Returns (word edit distance, reference words) after normalisation; levenshtein works on lists."""
    r, p = normalize(ref).split(), normalize(pred).split()
    return levenshtein(r, p), len(r)


def _rate(rows: list[dict], e: str = "edits", n: str = "chars") -> float | None:
    total = sum(r[n] for r in rows)
    return sum(r[e] for r in rows) / total if total else None


def aggregate(rows: list[dict]) -> dict:
    """rows: {unit, lang, quality, variant, edits, chars[, w_edits, words]}. Micro-averaged."""
    out: dict = {"overall": _rate(rows)}
    wer = [r for r in rows if "w_edits" in r]  # rows from before WER was added are skipped
    out["wer_overall"] = _rate(wer, "w_edits", "words") if wer else None
    for key in ("lang", "quality", "variant", "unit"):
        groups: dict[str, list[dict]] = defaultdict(list)
        for r in rows:
            groups[r[key]].append(r)
        out[f"by_{key}"] = {k: _rate(v) for k, v in sorted(groups.items())}
        out[f"wer_by_{key}"] = {
            k: _rate([r for r in v if "w_edits" in r], "w_edits", "words")
            for k, v in sorted(groups.items())
        }
    return out
