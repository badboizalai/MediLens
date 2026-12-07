# Service Level Objectives

Window: 30 days rolling. Source of truth for targets: NFR-01..NFR-04, NFR-06, NFR-13 in `docs/plan/project-plan.en.md` §16.1. Generic catalog: `.claude/skills/medilens-sre-operations/references/slo-catalog.md`. Alarms and the ops dashboard are in `infra/terraform/modules/observability`; every alarm links a runbook in `docs/runbooks/` (NFR-13).

| SLO | SLI (good / valid) | Target | Error budget / 30 d | NFR | Source |
| --- | --- | --- | --- | --- | --- |
| api-availability | ALB target responses that are not 5xx / all target responses | 99.5% | 0.5% of requests (~3h36m full-outage equivalent) | NFR-01 | ALB `HTTPCode_Target_5XX_Count`, `RequestCount` |
| api-latency | Requests with target response time below 300 ms / all requests (alarm proxy: p95) | p95 <= 300 ms (95% good) | 5% of requests | NFR-02 | ALB `TargetResponseTime` |
| document-processing | Documents reaching a terminal-for-pipeline state within 2 min of upload / documents uploaded | 95% | 5% of documents | NFR-04 | app metric; proxy: jobs queue `ApproximateAgeOfOldestMessage` |
| pipeline-durability | Uploaded documents not lost or stuck in a DLQ / uploaded documents | 100% of accepted uploads (0 loss) | 0; any DLQ message is a ticket | NFR-06 | SQS DLQ depth |
| worker-capacity | Minutes with running ECS tasks == desired / minutes | 99.5% | 0.5% of minutes | NFR-01, NFR-04 | ECS Container Insights |
| ai-gateway-availability | Provider attempts that do not fail (error, timeout, circuit open) / attempts (alarm proxy: failure ratio) | 99.5% (catalog) | 0.5% of attempts | catalog | `MediLens/AiGateway` `AiProviderFailure` (1 fail / 0 ok) |
| ai-cost-guardrail | Days with spend <= daily budget / days | 100% (alert at 80%) | 0 | NFR-15 | `MediLens/AiGateway` `AiCostUsd` |

## Alarm to SLO map

| Alarm (suffix after `medilens-<env>-`) | Protects | Runbook |
| --- | --- | --- |
| alb-5xx-rate, alb-unhealthy-targets | api-availability | `docs/runbooks/alb-5xx-rate.md`, `docs/runbooks/alb-unhealthy-targets.md` |
| alb-latency-p95, rds-cpu-high | api-latency | `docs/runbooks/alb-latency-p95.md`, `docs/runbooks/rds-cpu-high.md` |
| jobs-queue-oldest-message-age | document-processing | `docs/runbooks/queue-oldest-message-age.md` |
| jobs-dlq-not-empty, api-events-dlq-not-empty, rds-free-storage-low | pipeline-durability | `docs/runbooks/dlq-not-empty.md`, `docs/runbooks/rds-free-storage-low.md` |
| ecs-api-running-below-desired, ecs-worker-running-below-desired | worker-capacity | `docs/runbooks/ecs-running-below-desired.md` |
| ai-gateway-availability | ai-gateway availability | `docs/runbooks/ai-provider-fallback.md` |
| ai-budget-warning, ai-daily-budget | ai-cost-guardrail | `docs/runbooks/ai-cost-daily-budget.md` |

AI alarms: alarmed in Terraform, not applied; prod only (`enable_ai_cost_monitoring`). Assumptions (VERIFY): the failure-ratio threshold is 5% (`ai_gateway_failure_ratio_threshold`), not the 0.5% budget, until real traffic exists; the daily budget is the 1 USD placeholder. Decided by AI under owner's full authority 2026-12-05, owner may revert.

## Burn-rate alert policy

Burn rate = observed error ratio / allowed error ratio (budget). Multi-window: both windows must exceed the rate.

| Severity | Burn rate | Long / short window | Budget consumed | Action |
| --- | --- | --- | --- | --- |
| Page (SEV2) | 14.4x | 1 h / 5 min | 2% in 1 h | page on-call |
| Page (SEV2) | 6x | 6 h / 30 min | 5% in 6 h | page on-call |
| Ticket (SEV3) | 1x | 3 d / 6 h | on track to exhaust | ticket, next business day |

Implemented: threshold alarms in the module, plus multi-window burn-rate alarms for api-availability (1h/5m at 14.4x and 6h/30m at 6x, composite pages; `enable_burn_rate_alarms`, prod only; runbook `docs/runbooks/slo-burn-rate.md`). The 1x 3d/6h ticket tier and api-latency burn-rate are not implemented yet.

## Error budget policy

- More than 50% of budget left: normal delivery.
- 0-50% left: reliability items first in the sprint.
- Exhausted: freeze Normal changes except reliability and security fixes until back within target. Record the decision in the weekly status.
- Review budgets monthly in the ops report (`.claude/skills/medilens-sre-operations/assets/monthly-ops-report.md`); compute with `.claude/skills/medilens-sre-operations/scripts/error_budget.py`.

## Notification

Alarms publish to the KMS-encrypted SNS topic `medilens-<env>-alarms`; subscribe on-call by setting `alert_email` (confirm the subscription). Alarm text and runbooks must never contain PHI: use document/job ids only.
