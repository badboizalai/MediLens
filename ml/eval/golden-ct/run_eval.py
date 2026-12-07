"""Offline eval of CT report extraction on the synthetic golden set (S23-T225).

Reuses ml/eval/extraction (field F1, region accuracy, citation validity). No network, no model:
the default predictor is an echo stub (returns the gold), so it checks the harness and the data.
A real predictor plugs in as `predict(record) -> fields` or via --pred <jsonl>.
Usage: python ml/eval/golden-ct/run_eval.py [--pred predictions.jsonl]
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "extraction"))

from extraction_eval import metrics  # noqa: E402

GOLD = HERE / "golden.jsonl"


def load(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def echo_predict(rec):
    return rec["fields"]


def evaluate(pred_recs=None):
    gold = load(GOLD)
    if pred_recs is None:
        pred_recs = [{"doc_id": r["doc_id"], "fields": echo_predict(r)} for r in gold]
    return metrics.score({r["doc_id"]: r for r in gold}, {r["doc_id"]: r for r in pred_recs})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", type=Path)
    args = ap.parse_args()
    rep = evaluate(load(args.pred) if args.pred else None)
    print(
        f"docs={rep['gold_docs']} field_f1={rep['overall']['f1']:.3f} "
        f"region_acc={rep['region_accuracy']['value']:.3f} "
        f"citation_validity={rep['citation_validity']['value']:.3f}"
    )


if __name__ == "__main__":
    main()
