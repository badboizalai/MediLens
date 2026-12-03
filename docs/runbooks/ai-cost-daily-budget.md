# Runbook: AI daily budget exceeded

| Field | Value |
| --- | --- |
| Alarm | `medilens-prod-ai-daily-budget` (sum of `AiCostUsd` over 24h above `ai_daily_budget_usd`, default 1 USD = LLM cap 30 USD/month) |
| Severity | SEV3 (ticket, same business day) |
| Owner role | medilens-mlops-engineer; cost watch: medilens-sre-operations |
| Dashboard | CloudWatch `medilens-prod-ai-cost` (cost/day, cache hit rate, S to M escalation rate) |

## Symptoms and impact
AI spend is running above the budget. No user impact yet; the risk is the monthly cap.

## Triage (<= 30 min)
1. Dashboard: did cache hit rate drop (cache broken or TTL/config change) or escalation rate rise (Tier S confidence regression after a prompt or model change)?
2. Check for a traffic spike or a retry loop: job queue depth and `docs/runbooks/dlq-not-empty.md`.
3. Per-document view: `analytics.mart_run_metrics` (`usd_per_doc` by model and prompt version).

## Mitigation
- Bad prompt/model release: roll back via AppConfig (`docs/runbooks/rollback.md`).
- Retry loop: fix or purge per the DLQ runbook.
- Genuine growth: tighten per-user quota, then raise `ai_daily_budget_usd` through a reviewed PR.

## Verification
Next day's `AiCostUsd` sum is below the threshold and the alarm returns to OK.

## Escalation
Spend above 3x budget in a day: page medilens-sre-operations and the product owner, and consider disabling Tier M escalation.

## Follow-up
Record cause and cost in the weekly status; update `docs/mlops/cost-dashboard.md` if a metric was missing.
