# Model bake-off harness (S24-T234)

Offline comparison of N candidate models/prompts over a golden set (e.g. `golden-v3`).
Stdlib only; reuses `ml/eval/extraction` metrics. Synthetic data only.

```bash
python3 ml/eval/bakeoff/model_bakeoff.py ml/eval/bakeoff/config.example.json \
  --out-md bakeoff.md --out-json bakeoff.json
```

- Candidate kinds: `recorded` (JSONL: `doc_id`, `fields`, optional `latency_ms`, `tokens_in`,
  `tokens_out`) and `stub` (echoes gold; plumbing check only). Live API predictors are not implemented.
- Metrics: field F1, region accuracy, citation validity, cost/doc (tokens x config price), p95 latency.
  Docs with no recorded output are scored as failures (and counted under `Missing`).
- Prices carry `source`, `date` and `verify`; a verify-flagged price is marked `(VERIFY price)`.
- Rule: a challenger is `PROMOTE` only if every gate metric >= champion - tolerance AND cost or p95
  latency is strictly better (both known). Safety metric `citation_validity` has tolerance 0.
  Otherwise `HOLD` with reasons. Faithfulness is not scored offline yet.

Tests: `uv run pytest ml/eval/bakeoff -q`. See `docs/ai/bakeoff.md` for the quarterly process.
