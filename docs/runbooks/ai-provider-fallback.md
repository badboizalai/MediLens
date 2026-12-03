# Runbook: switch the AI Gateway to the fallback provider

| Field | Value |
| --- | --- |
| Trigger | Primary LLM/OCR provider outage or sustained `provider_error` / `provider_timeout` from the AI Gateway; or a provider-side incident notice |
| Flag | AppConfig `ai_fallback_provider` (`enabled`, attribute `provider`), see `docs/operations/feature-flags.md` |
| Severity | SEV2 while extraction or Q&A is down |
| Owner role | medilens-mlops-engineer; deploy: medilens-cloud-devops-engineer |
| Registry | `ml/registry/models.toml`; provider allowlist in `apps/ai-gateway/config/gateway.toml` |

## Symptoms and impact
Extraction jobs fail or time out at the AI Gateway; Q&A returns 502/504. Users see documents stuck in processing.

## How it works
The gateway reads the flag from the AppConfig agent sidecar (`AI_GATEWAY_APPCONFIG_URL`, for example `http://localhost:2772/applications/<app>/environments/<env>/configurations/<profile>`), caches it 45 s, and fails safe to "no fallback" on any error. It switches only if `provider` is in `[allowlist].providers` and a provider of that name is wired in. The model allowlist still applies. If `AI_GATEWAY_APPCONFIG_URL` is unset the feature is off.

## Triage (<= 5 min)
1. Confirm it is the provider, not us: AI Gateway error rate on the `medilens-prod-ai-cost` dashboard and the provider status page.
2. Check the fallback is allowed: `providers` in `apps/ai-gateway/config/gateway.toml` contains the target (for example `bedrock`) and its Model Card exists in `docs/ai/model-cards/`.
3. Redaction is provider-independent and stays on. Do not skip it to "get through".

## Mitigation: flip the flag
1. PR: in `infra/terraform/envs/prod/appconfig.tf` set `ai_fallback_provider` to `enabled = true` with `provider = "bedrock"`. The flag owner reviews.
2. After merge CI applies and runs `aws appconfig start-deployment` with `medilens-prod-linear-10m`. That strategy is linear 20% per step over 10 min plus a 10 min bake, so it does NOT meet the 5 minute target by itself.
3. Emergency (owner action, not in Terraform today): the platform owner starts the same hosted version with an all-at-once strategy (`AppConfig.AllAtOnce`, 0 min deployment, 0 min bake) via `aws appconfig start-deployment`. This reaches the sidecar in under a minute; the gateway picks it up within the 45 s cache. Provisioning a named `medilens-prod-all-at-once` strategy in Terraform is a follow-up. Record the use in the incident log.

## Verification
- `curl -s http://localhost:2772/applications/<app>/environments/<env>/configurations/<profile>` from the task shows `enabled: true`.
- Gateway success rate recovers within 2 minutes; the `provider` in completion logs shows the fallback.
- Cost per document stays near the dashboard baseline (a different provider has different prices; check `AiCostUsd`).

## Rollback
Set `enabled = false` and redeploy the same way (all-at-once during an incident), or `aws appconfig stop-deployment` while a linear rollout is in progress. Any agent or flag read error already reverts to the primary provider.

## Escalation
Fallback also failing: page medilens-sre-operations, consider pausing the upload queue (`docs/runbooks/dlq-not-empty.md`), and tell the product owner.

## Follow-up (Terraform, not done here)
- IAM: task role needs `appconfig:GetLatestConfiguration` and `appconfig:StartConfigurationSession` on the prod application/environment/profile.
- Run the AppConfig agent sidecar container in the ai-gateway ECS task and set `AI_GATEWAY_APPCONFIG_URL`.
- Add an all-at-once deployment strategy and restrict who may use it.
- Wire the real fallback provider adapter into the gateway (the stub is the only implementation in v0).
