# Runbook: v1 canary release to 100% (prod API)

| Field | Value |
| --- | --- |
| Applies to | prod API release (`medilens-prod-api`), v1 launch and later releases |
| Owner role | medilens-sre-operations (executes); medilens-cloud-devops-engineer (infra) |
| Decision owner | Release manager (`<release-manager>`) decides go/abort; on-call SRE (`<oncall-sre>`) may abort alone on any criterion below. Product manager informed; CSO consulted if the change touches medical wording or the viewer |
| Rollback | `docs/runbooks/rollback.md` (target < 10 min) |
| Status | KIT. No canary has been run; nothing here records a result |

## What the code actually supports

Source: `infra/terraform/envs/prod/bluegreen.tf`.

- CodeDeploy ECS blue/green, config `CodeDeployDefault.ECSCanary10Percent5Minutes`: **10% for 5 minutes, then 100%**. It is a two-step canary. There is no weighted target-group step at 5% or 25%, and no manual approval step (`action_on_timeout = CONTINUE_DEPLOYMENT`).
- Green is reachable before any traffic on the test listener `:8443` (VPC only).
- Blue tasks stay **10 minutes** after success (`termination_wait_time_in_minutes`), so rollback in that window is a traffic flip.
- Auto-rollback events: `DEPLOYMENT_FAILURE` and `DEPLOYMENT_STOP_ON_ALARM`. The alarms wired into the deployment group are only `medilens-prod-alb-5xx-rate` and `medilens-prod-alb-latency-p95`.
- **Not wired into CodeDeploy** (a human watches them): `medilens-prod-api-availability-burn-fast`, `medilens-prod-api-availability-burn-slow` (prod only, `enable_burn_rate_alarms`), `medilens-prod-alb-unhealthy-targets-green`, `medilens-prod-alb-unhealthy-targets`.
- A 5% / 25% / 100% sequence would need a custom CodeDeploy deployment config or a Terraform change (cloud-devops-engineer, Normal change). It is not implemented. This runbook therefore uses the real 10% / 5 min step, then a **human hold after 100%** (the stages below).
- AppConfig is listed in the architecture (`docs/architecture/SAD.md`) but no flag or profile definitions exist in Terraform in this repo. Confirm the flag names and the AppConfig application with cloud-devops-engineer before launch day. Until then flag rollback is unverified.

## Pre-checks (T-30 min)

1. No open SEV1/SEV2 incident; no alarm in ALARM on dashboard `medilens-prod-ops`.
2. Error budget left > 50% (`.claude/skills/medilens-sre-operations/scripts/error_budget.py`); if not, see the error budget policy in `docs/operations/slo.md`.
3. Release gate evidence attached (QC GO). Image is an immutable ECR tag; previous known-good task definition revision noted.
4. Migrations are expand-only (see `rollback.md`).
5. `medilens-prod-api-availability-burn-*` and `medilens-prod-alb-unhealthy-targets-green` exist and are OK; the alarm SNS topic `medilens-prod-alarms` reaches on-call.
6. Rollback commands from `rollback.md` open in a terminal; a second person is on the call.

## Stages

| Stage | Traffic to green | How | Hold | Gate to continue |
| --- | --- | --- | --- | --- |
| 0 Pre-cutover | 0% (test listener `:8443`) | `aws deploy create-deployment` with the names in `rollback.md`; smoke on `:8443` | until green healthy, max 15 min | `UnHealthyHostCount` for the green TG = 0; smoke (`/healthz`, one authenticated read with a synthetic user) passes |
| 1 Canary | 10% | CodeDeploy canary step (automatic) | 5 min (config) | no abort criterion; CodeDeploy continues itself |
| 2 Cutover | 100% | CodeDeploy (automatic) | 10 min, blue kept | no abort criterion; rollback is `stop-deployment --auto-rollback-enabled` |
| 3 Soak | 100%, blue terminated | human watch | 60 min (SRE), then hand over to `launch-watch-48h.md` | no abort criterion; from here rollback is a redeploy of the previous revision (`rollback.md` step 2) |

Tighter 5% / 25% steps are an infra change, not a runbook option (see above).

## Abort criteria (any one: abort)

| Criterion | Source (exists in Terraform) | Automatic? | Action |
| --- | --- | --- | --- |
| 5xx rate above 2% for 5 min | alarm `medilens-prod-alb-5xx-rate` | yes (CodeDeploy) | auto-rollback; confirm and open incident |
| p95 response time above the alarm threshold | alarm `medilens-prod-alb-latency-p95` (SLO p95 <= 300 ms, NFR-02) | yes (CodeDeploy) | auto-rollback; confirm and open incident |
| Green target group unhealthy for 2 min | alarm `medilens-prod-alb-unhealthy-targets-green` (`UnHealthyHostCount` > 0) | no | SRE runs `stop-deployment --auto-rollback-enabled` |
| Fast burn: 14.4x on 1h and 5m | composite `medilens-prod-api-availability-burn-fast` | no | SRE rolls back; SEV2 per `slo-burn-rate.md` |
| Slow burn: 6x on 6h and 30m | composite `medilens-prod-api-availability-burn-slow` | no | during the soak, roll back unless the cause is shown unrelated to the release |
| No healthy API target | alarm `medilens-prod-alb-unhealthy-targets` | no | SEV1; roll back immediately |
| API or worker tasks below desired | alarms `medilens-prod-ecs-api-running-below-desired`, `medilens-prod-ecs-worker-running-below-desired` | no | roll back if it started after cutover |
| Jobs DLQ or events DLQ not empty | alarms `medilens-prod-jobs-dlq-not-empty`, `medilens-prod-api-events-dlq-not-empty` | no | pause; if new messages trace to the release, roll back (`dlq-not-empty.md`) |
| Safety report (wrong region/severity/missing finding) tied to the release | `docs/support/safety-feedback-triage.md` | no | CSO decides; default is disable flag / roll back |

Low traffic can trip ratio alarms on a few errors; check `RequestCount` before reading a burn alarm (see `slo-burn-rate.md`). Ask the decision owner rather than skipping an abort.

## AppConfig flag rollback (before an app rollback)

If the problem sits behind a feature flag, turn the flag off first: it is faster than a deployment and does not touch the schema. Use the AppConfig application/environment/profile named by cloud-devops-engineer (not defined in this repo yet; see above). Deploy the previous configuration version, then verify the symptom stops. If it does not stop within 5 minutes, roll back the app per `rollback.md`. The AI provider fallback is also an AppConfig switch (`queue-oldest-message-age.md`).

## Verification and close

1. `/healthz` 200 on the public host; `medilens-prod-alb-5xx-rate`, `...-alb-latency-p95`, `...-api-availability-burn-fast`, `...-burn-slow`, `...-alb-unhealthy-targets-green` all OK; `HealthyHostCount` >= 3.
2. Decision owner records go / abort and time in the change record.
3. Start `docs/runbooks/launch-watch-48h.md` (T0 = end of stage 2).

## Record (left empty; fill during the real release)

| Date | Release id / image tag | Deployment id | Stage reached | Decision (go/abort) | Decided by | Alarm states | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |

## Escalation
On-call SRE, then release manager; SEV rules in `docs/operations/slo.md` and `slo-burn-rate.md`. Notes must never contain PHI; use deployment and job ids only.

## Follow-up
Run the rollback test plan in `rollback.md` before first prod go-live (it is NOT RUN). If 5% / 25% steps are wanted, open a Normal change for cloud-devops-engineer.
