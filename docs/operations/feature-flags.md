# Feature flags (AWS AppConfig) and cost budget

Terraform: `infra/terraform/modules/appconfig`, `envs/prod/appconfig.tf`. App `medilens-prod`, environment `prod`, profile `feature-flags` (type `AWS.AppConfig.FeatureFlags`).

## Flags (v1)

| Flag | Default | Owner | Purpose |
| --- | --- | --- | --- |
| `beta_invite_only` | on | product-manager | Beta gating: only invited users can sign up. Turn off at public launch. |
| `ai_fallback_provider` (`provider` attr, `none`) | off | mlops-engineer | Switch AI Gateway to the fallback LLM/OCR provider (< 5 min). |
| `viewer_3d_enabled` | on | frontend-engineer | Off forces the 2D body viewer fallback. |

New features ship with the flag off. The repo had no flag names in code yet; these are the v1 set from the plan (beta gating, AI fallback, 3D/2D fallback).

## How to flip
1. Edit the `flags` map in `envs/prod/appconfig.tf` and open a PR (the flag owner reviews).
2. After merge, CI applies (new hosted version only) then runs `aws appconfig start-deployment` with strategy `medilens-prod-linear-10m`: linear 20% per step over 10 min, then 10 min bake. Nobody applies or deploys by hand on prod.

## Rollback
`aws appconfig stop-deployment` while in progress (AppConfig reverts to the previous version), or revert the PR and redeploy. During a SEV do not wait for the bake.

## Follow-ups (not in this task)
- The api reads flags via `medilens.core.flags.flag_enabled` from the AppConfig Agent sidecar (`APPCONFIG_URL`, e.g. `http://localhost:2772/applications/medilens-prod/environments/prod/configurations/feature-flags`; empty = off). 60 s cache, 1 s timeout; on any error or missing flag it falls back to the settings default (`ct_enabled` = false).
- Infra owner: add the AppConfig agent sidecar and `appconfig:GetLatestConfiguration` to the api task role (not done here); ai-gateway still has no reader.
- CloudWatch alarm monitors for auto-rollback; CI deploy step.

## Cost budget
`modules/budget`: monthly USD budget `monthly_budget_usd`, default 100 (plan s12.2: cloud <= 50 + LLM <= 30 + headroom). Alerts: 80% actual and 100% forecasted, emailed to `alert_email`. The alarms SNS topic is not used yet because its CMK/policy do not allow `budgets.amazonaws.com`; wire it as a follow-up.

## CT viewer flag (web)
Locally set `CT_VIEWER_ENABLED=true` (env) for the API; prod uses AppConfig flag `ct_viewer_enabled`.
