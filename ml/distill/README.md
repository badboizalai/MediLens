# ml/distill: distillation pipeline skeleton (S24-T231)

Stages (plain functions in `pipeline.py`): `select` -> `build_pairs` -> `split` (+ leakage check)
-> `StubStudent.fit` -> `evaluate` (reuses `ml/eval/extraction` metrics) -> manifest + model-card stub.
Plan and gates: `docs/ai/distill-plan.md`.

```
python3 ml/distill/pipeline.py --dry-run --out-dir /tmp/distill-out
uv run pytest ml/distill -q
```

- Dry run only: shipped fixtures are synthetic; the teacher is recorded outputs in JSONL, never a live API.
- `StubStudent` is a per-unit majority lookup, not a model. No weights, no GPU, no downloads.
- Refuses `data/raw`, `ml/datasets/real`, `imaging/dicom-real` and every `ml/eval/golden-*` path;
  records must be synthetic or consented + de-identified donations.
- Metrics are on a synthetic held-out split: not a quality claim.
