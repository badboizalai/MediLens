# Runbook: api-availability SLO burn rate

| Field | Value |
| --- | --- |
| Alarm | `medilens-prod-api-availability-burn-fast` (1h and 5m both above 7.2% 5xx = 14.4x budget), `medilens-prod-api-availability-burn-slow` (6h and 30m both above 3% = 6x) |
| Severity | SEV2 (page) |
| SLO | api-availability 99.5% (NFR-01), see `docs/operations/slo.md` |
| Owner role | medilens-sre-operations; code fixes: medilens-backend-engineer |
| Dashboard | CloudWatch `medilens-prod-ops` |

## Symptoms and impact
The error budget is burning fast: fast = 2% of the 30-day budget per hour, slow = 5% per 6 hours. The short window confirms the problem is still happening.

## Triage (<= 5 min)
1. Follow `docs/runbooks/alb-5xx-rate.md` triage (which route, which task, recent deploy).
2. Check for an in-flight deploy: green TG health (`medilens-prod-alb-unhealthy-targets-green`) and `docs/runbooks/rollback.md`.
3. Compute remaining budget with `.claude/skills/medilens-sre-operations/scripts/error_budget.py`.

## Mitigation
Roll back a bad deploy (`docs/runbooks/rollback.md`); otherwise fix per the 5xx runbook. Low-traffic periods can trip the alarm on a handful of errors; confirm the request count before escalating.

## Verification
Both component alarms (`...-burn-<tier>-long` and `-short`) return to OK and the composite clears.

## Escalation
SEV2 incident; escalate to SEV1 if the API is fully down (`docs/runbooks/alb-unhealthy-targets.md`).

## Follow-up
Record budget consumed in the weekly status; apply the error budget policy in `docs/operations/slo.md`.
