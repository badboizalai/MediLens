# Runbook: ECS service running below desired

| Field | Value |
| --- | --- |
| Alarms | `medilens-<env>-ecs-api-running-below-desired`, `medilens-<env>-ecs-worker-running-below-desired` (desired - running > 0 for 5 min) |
| Severity | SEV2 for api, SEV3 for worker (SEV2 if the jobs queue age alarm also fires) |
| SLO | worker-capacity (NFR-01, NFR-04) |
| Owner role | medilens-sre-operations |
| Dashboard | CloudWatch `medilens-<env>-ops` |

## Symptoms and impact
api: reduced capacity, higher latency, possible 5xx. worker: documents wait longer; processing SLO at risk.
Set `SVC` to `medilens-ENV-api` or `medilens-ENV-worker`.

## Triage (<= 5 min)
1. Events: `aws ecs describe-services --cluster medilens-ENV --services SVC --query 'services[0].events[:10].[createdAt,message]' --output text`
2. Stopped task reasons: `aws ecs list-tasks --cluster medilens-ENV --service-name SVC --desired-status STOPPED` then `aws ecs describe-tasks --cluster medilens-ENV --tasks <id> --query 'tasks[].[stoppedReason,containers[].reason]'`
3. Typical causes: image pull failure (ECR, VPC endpoint), OOM (`OutOfMemoryError` in stopped reason), failing startup (log group `/ecs/SVC`), Fargate capacity or Spot interruption (worker), missing secret/KMS permission.
4. Logs: `aws logs tail /ecs/SVC --since 15m --filter-pattern ERROR`

## Mitigation
1. Bad deploy: roll back with `aws ecs update-service --cluster medilens-ENV --service SVC --task-definition <previous-revision>`.
2. OOM: raise task memory through a Terraform PR (emergency change if SEV2).
3. Transient capacity or Spot loss: `aws ecs update-service --cluster medilens-ENV --service SVC --force-new-deployment`.
4. Image pull or permission errors: check the ECR image tag exists (`aws ecr describe-images --repository-name medilens-ENV/api`) and IAM/KMS grants in Terraform.

## Verification
runningCount == desiredCount for 15 min and the alarm is OK.

## Escalation
api below 1 running task: treat as `docs/runbooks/alb-unhealthy-targets.md` (SEV1). Unresolved after 30 min: SEV2 and page cloud-devops.

## Follow-up
Fix the root cause; adjust autoscaling or sizing; update this runbook.
