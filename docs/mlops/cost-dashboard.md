# AI cost dashboard (S17-T167)

| Question | Source |
| --- | --- |
| USD per document | `analytics.mart_run_metrics.usd_per_doc` (daily mart, from `clinical.extraction_runs.cost_usd`; k-suppressed aggregates, no PHI) |
| Cache hit rate | EMF `AiCacheHit` (0/1 per provider-or-cache call), CloudWatch Average |
| Tier escalation rate | EMF `AiEscalated` (0/1 per cascade request, S to M), CloudWatch Average |
| Daily spend + alarm | EMF `AiCostUsd` Sum per day vs `ai_daily_budget_usd` |

The gateway (`gateway.emit_metrics`) writes one CloudWatch EMF line per call to namespace `MediLens/AiGateway`, dimension `Service=ai-gateway`; values only, no prompt or identifiers. Terraform: `infra/terraform/modules/observability/ai_cost.tf`, switched on by `enable_ai_cost_monitoring` (prod). Budget default 1 USD/day follows the cost plan (LLM at most 30 USD/month). Alarm runbook: `docs/runbooks/ai-cost-daily-budget.md`.

## Known gaps
- EMF extraction needs the ai-gateway container to log the bare JSON message to CloudWatch Logs (awslogs). The gateway has no logging config yet; a formatter that prefixes level/time would stop metrics. Verify in staging before relying on the alarm.
- No new mart view: per-run cost is already in `mart_run_metrics`; cache and escalation are not stored in the DB, so they live in CloudWatch only.
