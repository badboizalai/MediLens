# Runbook: prod API rollback (blue/green)

Target: **rollback < 10 minutes** (plan D138). Owner: sre-operations. Infra: `infra/terraform/envs/prod/bluegreen.tf`.

## How a release works
CodeDeploy (ECS, canary 10% / 5 min) shifts traffic from the blue to the green task set. The test listener (:8443, VPC only) serves green before cutover.
Blue tasks are kept **10 minutes** after success (`termination_wait_time_in_minutes`). The deployment auto-rolls back on a failed deployment or when
`medilens-prod-alb-5xx-rate` or `medilens-prod-alb-latency-p95` alarms during the shift.

## Manual rollback
Names: app `medilens-prod-api`, group `medilens-prod-api`, cluster/service `medilens-prod` / `medilens-prod-api`.

1. **Deployment in progress or inside the 10 min wait (fast path, seconds):**
   `aws deploy stop-deployment --deployment-id <id> --auto-rollback-enabled` (traffic returns to blue).
   The deployment stays in progress during the 10 min wait, so this also works right after cutover. Once it shows Succeeded, use step 2.
2. **After the wait window (blue terminated):** redeploy the previous known-good image.
   Find it: `aws ecs describe-task-definition --task-definition medilens-prod-api:<previous-revision>` (or the previous immutable ECR tag/digest in the release notes).
   `aws deploy create-deployment --application-name medilens-prod-api --deployment-group-name medilens-prod-api --revision file://appspec-previous.json`
   (appspec points at the previous task definition ARN; container `medilens-prod-api`, port 8000).
3. **Tag revert:** ECR tags are IMMUTABLE; never retag. Revert means deploying the older tag/digest, then reverting the release commit on `main`.
4. Verify: `/healthz` 200 on the public host, ALB 5xx and p95 alarms OK, `HealthyHostCount` on the active target group >= 3.
5. Terraform note: the api service ignores `task_definition`/`load_balancer`/`desired_count` drift (CodeDeploy owns them). Do not `terraform apply` mid-incident.

## Database migrations (expand/contract)
- A release may only **expand** (add nullable columns/tables/indexes, backwards compatible with the previous app version).
- **Contract** (drop/rename/NOT NULL on old data) ships in a **later** release, after the previous version is gone and a rollback is no longer needed.
- No destructive migration in the same release as the code that stops using the old shape. Rolling back the app never rolls back the schema.
- If a migration itself is the problem: restore is a DB action (PITR, see `dr-drill.md`), not an app rollback; escalate to SEV1.

## Rollback test plan (NOT RUN: deploy-time, human)
Run in staging-like conditions before first prod go-live, then each quarter. Use a deliberately failing build (health check fails) and a slow build (latency alarm).

| # | Scenario | Expected | T0 (start) | T1 (rolled back, healthy) | Duration | Pass (< 10 min) |
|---|----------|----------|-----------|---------------------------|----------|-----------------|
| 1 | Green fails health checks | Auto rollback, blue serves 100% | | | | |
| 2 | Alarm fires during canary (induce 5xx) | `DEPLOYMENT_STOP_ON_ALARM` rollback | | | | |
| 3 | Manual `stop-deployment` mid-shift | Traffic back to blue | | | | |
| 4 | Manual rollback after cutover, inside 10 min wait | Blue still present, flip back | | | | |
| 5 | Redeploy previous revision after blue terminated | Previous image healthy, 3 tasks | | | | |
| 6 | Release with expand-only migration, app rolled back | Old app works on expanded schema | | | | |

Record: operator, deployment ids, alarm states, anything that took longer than expected. Status: **not run**.
