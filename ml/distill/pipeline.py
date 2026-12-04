"""Distillation pipeline skeleton (S24-T231). Plan: docs/ai/distill-plan.md.

Stages are plain functions. The teacher is a JSONL of recorded outputs (never a live API) and the
student is `StubStudent`, a deterministic majority baseline. No weights, no GPU, no downloads.
Dry run only: shipped fixtures are synthetic.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "ml" / "eval" / "extraction"))
from extraction_eval.metrics import score  # noqa: E402

# Real data and every golden set are never training input (plan sections 2 and 5).
FORBIDDEN = ("data/raw", "ml/datasets/real", "imaging/dicom-real", "ml/eval/golden-")


class DataPolicyError(ValueError):
    pass


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def check_path(path):
    p = Path(path).resolve()
    rel = p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p.as_posix()
    if rel.startswith(FORBIDDEN):
        raise DataPolicyError(f"refusing path under restricted data: {rel}")
    return p


def select(records):
    """Keep synthetic records, or donated ones that are consented AND de-identified."""
    for r in records:
        donated = r.get("source") == "donation" and r.get("consented") is True
        if not (r.get("source") == "synthetic" or (donated and r.get("deidentified") is True)):
            raise DataPolicyError(
                f"record {r.get('doc_id')} is not synthetic or consented+de-identified"
            )
    return list(records)


def build_pairs(records, teacher_outputs):
    """Join records with recorded teacher outputs by doc_id (a missing output raises KeyError)."""
    teacher = {t["doc_id"]: t["fields"] for t in teacher_outputs}
    return [
        {"doc_id": r["doc_id"], "unit": r["unit"], "text": r["text"], "label": teacher[r["doc_id"]]}
        for r in records
    ]


def check_leakage(train, test):
    both = {p["doc_id"] for p in train} & {p["doc_id"] for p in test}
    if both:
        raise DataPolicyError(f"document ids in both splits: {sorted(both)}")


def split(pairs, test_pct=25):
    """Deterministic split by hash of doc_id, then assert no id is in both splits."""
    train, test = [], []
    for p in pairs:
        h = int(hashlib.sha256(p["doc_id"].encode()).hexdigest(), 16) % 100
        (test if h < test_pct else train).append(p)
    check_leakage(train, test)
    return train, test


class StubStudent:
    """NOT a real model: predicts, per unit, the label most common in training (ties: smallest JSON)."""

    def __init__(self):
        self.by_unit = {}

    def fit(self, train):
        counts = {}
        for p in train:
            c = counts.setdefault(p["unit"], {})
            key = json.dumps(p["label"], sort_keys=True)
            c[key] = c.get(key, 0) + 1
        self.by_unit = {u: min(c, key=lambda k: (-c[k], k)) for u, c in counts.items()}
        return self

    def predict(self, unit):
        return json.loads(self.by_unit.get(unit, "{}"))


def evaluate(student, test, truth):
    gold = {p["doc_id"]: {"unit": p["unit"], "fields": truth[p["doc_id"]]} for p in test}
    pred = {p["doc_id"]: {"fields": student.predict(p["unit"])} for p in test}
    o = score(gold, pred)["overall"]
    return {
        "n_test": len(test),
        "field_f1": round(o["f1"], 4),
        "precision": round(o["precision"], 4),
        "recall": round(o["recall"], 4),
    }


def run(records_path, teacher_path, out_dir, test_pct=25):
    records_path, teacher_path = check_path(records_path), check_path(teacher_path)
    records = select(read_jsonl(records_path))
    pairs = build_pairs(records, read_jsonl(teacher_path))
    train, test = split(pairs, test_pct)
    student = StubStudent().fit(train)
    truth = {r["doc_id"]: r["fields"] for r in records}  # generator ground truth (synthetic)
    metrics = evaluate(student, test, truth)
    manifest = {
        "stub": True,
        "weights": None,
        "config": {"student": "StubStudent", "test_pct": test_pct, "teacher": "recorded-jsonl"},
        "data_sha256": {"records": sha256_file(records_path), "teacher": sha256_file(teacher_path)},
        "counts": {"train": len(train), "test": len(test)},
        "metrics": metrics,
    }
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (out / "MODEL_CARD.md").write_text(
        "# Model card (stub)\n\nDry-run `StubStudent` on synthetic data. No weights, not a model "
        f"result, no clinical claim (BR-042).\n\n- data: {manifest['data_sha256']}\n"
        f"- metrics (held-out synthetic split): {metrics}\n",
        encoding="utf-8",
    )
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", required=True, help="only mode supported")
    ap.add_argument("--records", default=HERE / "fixtures" / "records.jsonl")
    ap.add_argument("--teacher", default=HERE / "fixtures" / "teacher_outputs.jsonl")
    ap.add_argument("--out-dir", default=HERE / "out")
    a = ap.parse_args(argv)
    print(json.dumps(run(a.records, a.teacher, a.out_dir), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
