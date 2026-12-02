# Runbook: ALB has no healthy targets

| Field | Value |
| --- | --- |
| Alarm | `medilens-<env>-alb-unhealthy-targets` (HealthyHostCount < 1 for 2 min) |
| Severity | SEV1 (page) |
| SLO | api-availability (NFR-01) |
| Owner role | medilens-sre-operations |
| Dashboard | CloudWatch `medilens-<env>-ops` |

## Symptoms and impact
The whole API is down (ALB returns 503). Full burn of the availability budget.

## Triage (<= 5 min)
1. Service state and recent events: `aws ecs describe-services --cluster medilens-ENV --services medilens-ENV-api --query 'services[0].{desired:desiredCount,running:runningCount,events:events[:5].message}'`
2. Target health reasons: `aws elbv2 describe-target-health --target-group-arn <tg-arn>` (arn: `aws elbv2 describe-target-groups --query "TargetGroups[?contains(TargetGroupName,'ENV')].TargetGroupArn"`).
3. Why tasks stop: `aws ecs list-tasks --cluster medilens-ENV --service-name medilens-ENV-api --desired-status STOPPED` then `aws ecs describe-tasks --cluster medilens-ENV --tasks <id> --query 'tasks[].stoppedReason'`.
4. Startup errors (names only): `aws logs tail /ecs/medilens-ENV-api --since 15m --filter-pattern ERROR`.

## Mitigation
1. Bad deploy: roll back with `aws ecs update-service --cluster medilens-ENV --service medilens-ENV-api --task-definition <previous-revision> --force-new-deployment`.
2. Failing health check due to the DB: see `docs/runbooks/rds-free-storage-low.md` and `docs/runbooks/rds-cpu-high.md`.
3. Out of capacity or image pull failure: see `docs/runbooks/ecs-running-below-desired.md`.
4. Security group or ALB config drift: compare with Terraform; fix through a PR, never ad hoc, unless SEV1 and recorded.

## Verification
HealthyHostCount >= 2 for 15 min; `curl -fsS https://<domain>/healthz` returns 200.

## Escalation
Open a SEV1 incident immediately, assign an incident commander (see incident-management reference). Notify medilens-security-engineer if the cause could be an attack (WAF spike) or data exposure.

## Follow-up
Post-mortem within 5 working days.
