# Quarterly model bake-off

Harness: `ml/eval/bakeoff/` (see its README). Owner: AI/ML engineer; reviewer: MLOps.

## How to run
1. Record candidate outputs offline on the golden set (`golden-v3`, `golden-ct`) into JSONL
   (`doc_id`, `fields`, `latency_ms`, `tokens_in`, `tokens_out`). Synthetic data only.
2. Copy `config.example.json`, set the champion (from `ml/registry/models.toml`), tolerances
   and prices (with `source`, `date`, `verify`).
3. `python3 ml/eval/bakeoff/model_bakeoff.py my-config.json --out-md bakeoff.md --out-json bakeoff.json`
4. A `PROMOTE` verdict is a recommendation only: promotion still goes through shadow/canary and the
   model-card/registry PR (MLOps review). Re-verify every `VERIFY` price first.

## Quarterly calendar
| Quarter | Window | Output |
| --- | --- | --- |
| Q1 | first 2 weeks of Jan | bake-off report committed under `docs/ai/` |
| Q2 | first 2 weeks of Apr | same |
| Q3 | first 2 weeks of Jul | same |
| Q4 | first 2 weeks of Oct | same |

Also run ad hoc when a provider changes pricing or deprecates the champion.
