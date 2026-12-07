# Self-host vs API break-even (S24-T233)

Question: at what documents per month does self-hosting LLM extraction on a GPU become cheaper than paying per token through the AI Gateway? Tool: `tools/finops/break_even.py` (stdlib only), inputs: `tools/finops/inputs.json`, tests: `tools/finops/test_break_even.py`.

**Every number in `inputs.json` is a placeholder assumption, not a price.** Each carries a `source` note, a `date` and `verify: true`; the script prints the VERIFY list on every run, and loading fails if a number lacks a source or date. Real values come from the provider price page (region, date), the ap-southeast-1 GPU price (`docs/mlops/gpu-serving.md` already marks availability and price as VERIFY), measured tokens per document (`mart_run_metrics`, `docs/mlops/cost-dashboard.md`) and a benchmark of the student model (`docs/ai/distill-plan.md` section 8). The output below shows the shape of the answer, not the answer.

## Model
- API per month = `docs x (tokens_in x price_in + tokens_out x price_out) / 1e6`.
- Self-host per month = `fixed + docs x variable`.
  - `fixed = ops_usd_per_month + gpu_usd_per_hour x idle_hours_per_month` (idle/warm hours; 0 means perfect scale-to-zero, which also hides cold-start delay).
  - `variable = gpu_usd_per_hour x gpu_seconds_per_doc / 3600 / utilisation`.
- Break-even `= fixed / (api_per_doc - variable)`. If `variable >= api_per_doc` self-host **never** breaks even and the script says so.
- Capacity: one always-on GPU serves `730 x 3600 x utilisation / gpu_seconds_per_doc` docs/month; a break-even above that is flagged because more GPUs add fixed cost the model does not include.

Not modelled (shortcut, upgrade when real data exists): quality difference, retraining cycles (distill plan), Spot interruptions, egress, one-off engineering cost, multiple GPUs, volume discounts and prompt caching on the API side (caching lowers API cost and moves break-even up).

## Script output with the placeholder inputs
```
docs/month   API USD   self-host USD   cheaper
       100      0.60          300.33   API
     1,000      6.00          303.33   API
    10,000     60.00          333.33   API
   100,000    600.00          633.33   API
 1,000,000   6000.00         3633.33   self-host
API per doc: 0.00600 USD; self-host variable per doc: 0.00333 USD; fixed per month: 300.00 USD
Break-even: 112,500 docs/month
VERIFY before use (placeholder inputs): api_in_usd_per_mtok, api_out_usd_per_mtok, tokens_in_per_doc, tokens_out_per_doc, gpu_usd_per_hour, gpu_seconds_per_doc, utilisation, idle_hours_per_month, ops_usd_per_month
```

## Sensitivity (one input changed, others at placeholder; break-even docs/month)
| Input | Low | Base | High |
| --- | --- | --- | --- |
| ops_usd_per_month (100 / 200 / 400) | 75,000 | 112,500 | 187,500 |
| idle_hours_per_month (0 / 100 / 300) | 75,000 | 112,500 | 187,500 |
| tokens_in_per_doc (1500 / 3000 / 6000) | 257,143 | 112,500 | 52,941 |
| gpu_seconds_per_doc (3 / 6 / 12) | 69,231 | 112,500 | never |
| utilisation (0.25 / 0.5 / 0.9) | never | 112,500 | 72,321 |
| gpu_usd_per_hour (0.5 / 1 / 2) | 57,692 | 112,500 | never |

Reading it: break-even is driven by per-document GPU efficiency (seconds, utilisation, hourly price), not by fixed costs. Once variable cost reaches the API cost per document, no volume helps. The fixed part (ops, idle) only moves where the curves cross. This matches plan 28.4 and `distill-plan.md` section 8: at personal scale (far below any plausible break-even) pay-per-token wins; self-host is worth revisiting only if measured volume approaches the break-even computed from verified inputs.

## How to use
1. Replace placeholders in `inputs.json` with verified values, update `source` and `date`, set `verify` to false per number.
2. `python3 tools/finops/break_even.py [other-inputs.json]`.
3. Record the verified result and decision in an ADR; do not quote this page's numbers.
