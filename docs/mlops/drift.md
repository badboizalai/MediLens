# Weekly AI drift monitoring (S24-T235)

Addresses the offline half of action A-6 in `regulatory/ai-impact-assessment.md`. Job: `ml/drift/drift_job.py`.

## What is monitored
Aggregates per week, current week vs a baseline window (a stable week after launch, refreshed after each approved model or prompt release):

| Signal | Alert when |
| --- | --- |
| Escalation rate Tier S to M, Tier M to L | absolute change > 0.10 / 0.05 |
| Mean confidence | absolute change > 0.05 |
| Schema-failure rate | absolute change > 0.02 |
| User-correction rate (review screen) | absolute change > 0.05 |
| Tokens per document | relative change > 25% |
| Page-class and `region_code` distributions | PSI > 0.2 (unseen categories floored at 1e-4) |

Constants and rationale live in `drift_job.py`; they are first guesses and need tuning after four real weeks. A missing signal also alerts. Reports carry numbers only, never category labels or text.

## Data source
Weekly export (JSON, shape in `ml/drift/README.md`) from the warehouse. Not executed in this task. Suggested query sources: `analytics.mart_run_metrics` (`correction_rate`, `docs`, cost) and `clinical.extraction_runs` (tier, confidence, schema outcome, tokens), grouped by ISO week and tier, with counts per page class and `region_code`. Apply the mart's k-suppression to small cells. Escalation is in CloudWatch EMF (`AiEscalated`) until stored in the DB (see `cost-dashboard.md`).

## Who is paged
Exit code 1 means alert. Page medilens-mlops-engineer (owner); medilens-sre-operations is the second contact. Severity SEV3 (same business day) unless schema-failure or correction rate also breaches, then treat as SEV2 and consider rollback.

## Runbook
1. Read the report; check whether a model/prompt release or a traffic mix change (new document source) happened that week.
2. Release-related: roll back via AppConfig, `docs/runbooks/rollback.md`; provider issue: `docs/runbooks/ai-provider-fallback.md`; cost side: `docs/runbooks/ai-cost-daily-budget.md`.
3. Mix-related and extraction still good: re-baseline and note the decision.
4. Quality loss: open an eval run on the golden set and inform the clinical safety officer.

## Follow-up (not in this task)
EventBridge schedule (weekly, Monday 02:00 ICT) starting an ECS task that runs the job and publishes a metric/alarm on non-zero exit; Terraform belongs to a cloud-devops task. Refusal and complaint monitors from A-6 are not covered.
