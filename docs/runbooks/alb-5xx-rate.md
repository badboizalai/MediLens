# Runbook: ALB 5xx rate

| Field | Value |
| --- | --- |
| Alarm | `medilens-<env>-alb-5xx-rate` (5xx / requests > 2% for 5 min) |
| Severity | SEV2 (page) |
| SLO | api-availability (NFR-01) |
| Owner role | medilens-sre-operations; code fixes: medilens-backend-engineer |
| Dashboard | CloudWatch `medilens-<env>-ops` |

## Symptoms and impact
Users see errors or failed loads from the API. Burns the availability budget (0.5%/month).

## Triage (<= 5 min)
Replace `ENV` with `staging` or `prod`.
1. Recent deploy? `aws ecs describe-services --cluster medilens-ENV --services medilens-ENV-api --query 'services[0].deployments'`
2. Are tasks healthy? See `docs/runbooks/alb-unhealthy-targets.md` and `docs/runbooks/ecs-running-below-desired.md`.
3. Error classes (ids and exception names only, no request bodies):
   `aws logs start-query --log-group-name /ecs/medilens-ENV-api --start-time $(date -d '-30 min' +%s) --end-time $(date +%s) --query-string 'fields @timestamp, level, event, error_type | filter level="ERROR" | stats count() by event, error_type | sort count() desc | limit 20'` then `aws logs get-query-results --query-id <id>`
4. Dependency: RDS alarms (`rds-cpu-high`, `rds-free-storage-low`) and AWS Health for the region.

## Mitigation
1. Deploy-related: roll back to the previous task definition: `aws ecs update-service --cluster medilens-ENV --service medilens-ENV-api --task-definition <previous-revision>`.
2. Capacity: scale out: `aws ecs update-service --cluster medilens-ENV --service medilens-ENV-api --desired-count <n>`.
3. DB-related: follow the RDS runbooks.

## Verification
5xx rate below 0.5% for 30 min and alarm back to OK.

## Escalation
Not mitigated in 30 min or all targets failing: declare SEV1 (see incident-management reference). Any sign that error output exposes record content: hand to medilens-security-engineer immediately.

## Follow-up
Ticket for root cause; post-mortem if more than 10% of the monthly budget was burnt.
