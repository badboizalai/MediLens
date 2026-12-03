# Runbook: v1.5 canary release plan (prod API)

| Field | Value |
| --- | --- |
| Applies to | v1.5 prod release (`medilens-prod-api`). Delta on top of `canary-release-v1.md`; steps not repeated here are unchanged |
| Owner role | medilens-sre-operations (executes); medilens-cloud-devops-engineer (infra, flags); medilens-qc-release-gatekeeper (GO evidence) |
| Decision owner | Release manager (`<release-manager>`) decides go/abort; on-call SRE (`<oncall-sre>`) may abort alone. Flag owners decide their own flag; CSO decides on any safety report |
| Rollback | `docs/runbooks/rollback.md`; flag-off first (below) |
| Status | PLAN ONLY. Nothing here records a result; the real release is a human action |

## What is reused from v1 (not restated)
Deploy mechanics, stages 0 to 3, pre-checks and the v1 abort table are in `canary-release-v1.md`: CodeDeploy `ECSCanary10Percent5Minutes` (10% for 5 min, then 100%, blue kept 10 min), auto-rollback on `medilens-prod-alb-5xx-rate` and `medilens-prod-alb-latency-p95` only. Run that runbook as is. This page adds the v1.5 scope, flag order, migrations and extra abort criteria.

## Scope (v1.5) and what is gated
Flags that exist today (`infra/terraform/envs/prod/appconfig.tf`): `beta_invite_only` (on), `ai_fallback_provider` (off, attribute `provider`), `viewer_3d_enabled` (on). **No flag exists in Terraform for any v1.5 feature.** Names below are PROPOSED; cloud-devops-engineer adds them to the `flags` map (default off, flag-owner review, per `docs/operations/feature-flags.md`) before launch day. `feature-flags.md` also says apps did not read AppConfig yet; confirm the reader is in the v1.5 image, otherwise a flag is not a rollback lever and rollback is a redeploy.

| Feature | Gate | Owner | Rollback lever |
| --- | --- | --- | --- |
| Digital import (text-layer PDF, `apps/worker/src/medilens_worker/importers`) | `digital_import_enabled` (proposed, off) | backend-engineer | flag off; already imported documents stay |
| Data donation (consent flows; consent-aware events, migration 0015) | `data_donation_enabled` (proposed, off) | regulatory-privacy-officer, backend-engineer | flag off; the withdrawal / DSR path must stay on and is not flagged |
| Anatomy templates and special anatomy (organ_status, devices, variants; migration 0014) | `anatomy_templates_enabled` (proposed, off); 3D uses existing `viewer_3d_enabled` (off = 2D fallback) | 3d-medical-artist, frontend-engineer | flag off; `viewer_3d_enabled` off |
| New Units (e.g. respiratory / kidney / urology, `docs/units/`) | `units_v15_enabled` (proposed, off; per-Unit attribute) | frontend-engineer | flag off; region codes stay valid |
| Model cascade (rule, Tier S, M, L, human; `apps/ai-gateway`) | thresholds are `AI_GATEWAY_*` env, provider is existing `ai_fallback_provider`; proposed `model_cascade_enabled` (off = single tier) | mlops-engineer | flag off, or `ai_fallback_provider` on (`ai-provider-fallback.md`) |

Migrations 0013 and 0015 have no flag and ship with the deploy.

## Order to turn flags on (after 100% and a clean soak)
Each flip is an AppConfig deployment (`medilens-prod-linear-10m`: 20% per step over 10 min, then 10 min bake). One flag at a time; hold 30 min and read the abort table before the next. Never flip during the CodeDeploy canary (one variable at a time).
1. `anatomy_templates_enabled` (read-mostly, lowest blast radius).
2. `units_v15_enabled` (one Unit at a time).
3. `digital_import_enabled` (adds worker load; watch queue age and DLQ).
4. `model_cascade_enabled` (changes cost and quality; mlops-engineer on the call).
5. `data_donation_enabled` last: the privacy officer confirms consent text and the DSR path are live first.

## Migrations in v1.5 (`apps/api/migrations/versions`)
| Rev | Change | Downgrade exists | Note |
| --- | --- | --- | --- |
| 0013 | `audit.audit_seq` global unique claim table; chain trigger becomes SECURITY DEFINER | yes (drops the table) | **Forward-only in prod.** Dropping the table loses the global-unique guard once events exist. The previous app works with the new trigger. Roll forward (`audit-integrity.md`) |
| 0014 | `identity.patient_profiles` adds `organ_status`, `devices`, `variants` (jsonb, default `[]`) | yes (drops columns) | Expand-only. **Do not downgrade once users saved special anatomy: the drop destroys patient-entered data.** The previous app ignores the columns: roll back the app, keep the schema |
| 0015 | `metrics.product_events(text)` definer function and column grants for `analytics_definer` | yes | Additive; safe to leave on app rollback |

Any later revision merged before the release cut is added here with the same notes. Rule: an app rollback never runs a downgrade (expand-only, `rollback.md`). Apply migrations before the deploy and take an RDS snapshot first (`dr-drill.md`).

## Abort criteria for v1.5 (adds to the v1 table)
| Criterion | Source | Automatic? | Action |
| --- | --- | --- | --- |
| 5xx rate, p95 latency | `medilens-prod-alb-5xx-rate`, `medilens-prod-alb-latency-p95` | yes (CodeDeploy) | auto-rollback |
| Fast / slow burn | `medilens-prod-api-availability-burn-fast` / `-burn-slow` | no | roll back (fast is SEV2) |
| Import failure rate | **No dedicated alarm exists.** Proxy: `medilens-prod-jobs-dlq-not-empty` and `medilens-prod-jobs-queue-oldest-message-age` (`queue-oldest-message-age.md`) plus failed documents on the ops dashboard | no | after `digital_import_enabled`: import-job DLQ messages, or failed imports above 5% in 30 min (proposed threshold), then flag off first |
| AI cost | `medilens-prod-ai-daily-budget` (24h sum of `AiCostUsd`; `enable_ai_cost_monitoring = true` in prod) | no | after `model_cascade_enabled`: flag off or `ai_fallback_provider`, per `ai-cost-daily-budget.md` |
| Audit chain write failures (0013) | `audit-integrity.md` | no | SEV2; roll forward, no downgrade |
| Safety report tied to a v1.5 feature | `docs/support/safety-feedback-triage.md` | no | CSO decides; default flag off |

Gap to close (cloud-devops-engineer, Normal change): add an import-failure alarm with a runbook link (checked by `tools/check_runbooks.py`) before relying on the proxy.

## Watch window
- Canary to soak: stages 0 to 3 of v1 (about 80 min).
- Per flag flip: 30 min hold, then 24 h owner watch on the matching alarm.
- Whole release: 48 h via `launch-watch-48h.md`; extended to 7 days for `data_donation_enabled` and `model_cascade_enabled` (the cost alarm is a 24 h window, so one day is the minimum signal).

## Rollback steps
1. Symptom behind a flag: flag off (AppConfig `stop-deployment` while running, or deploy the previous version); verify within 5 min.
2. Not fixed, or not flag-bound: `rollback.md` (traffic flip in the 10 min blue window, else redeploy the previous task definition).
3. No Alembic downgrade on prod for 0013 and 0014. 0015 may stay.
4. Open the incident; notes carry deployment and job ids only (no PHI).

## Success: "no rollback"
The release is successful only if, over the watch window: no CodeDeploy rollback, no `rollback.md` run, no flag reverted for a defect (a flag held off by plan does not count), no SEV1/SEV2 tied to v1.5, no abort alarm in ALARM, the AI daily budget alarm never fired, and zero Alembic downgrades. Any one failure is recorded as "rolled back".

## Record (left empty; fill during the real release)
| Date | Release id / image tag | Deployment id | Stage / flag | Decision | Decided by | Alarm states | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |
