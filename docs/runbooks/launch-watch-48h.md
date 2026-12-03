# Runbook: 48-hour launch watch

| Field | Value |
| --- | --- |
| Applies to | the first 48 hours after prod cutover (T0 = end of canary stage 2, see `canary-release-v1.md`) |
| Owner role | medilens-sre-operations; support lead and CSO contribute their rows |
| Dashboard | CloudWatch `medilens-prod-ops` |
| Status | KIT. Nothing has been observed yet; the record table is empty on purpose |

## Rules
- Two named people per shift (`<sre-1>`, `<sre-2>`); hand over in writing.
- Targets come from `docs/operations/slo.md`. Do not invent thresholds; if a value is not defined there or in Terraform, write "no threshold defined" and ask the decision owner.
- Any failed check: follow the linked runbook; abort/rollback decisions per `canary-release-v1.md` and `rollback.md`.
- No PHI in the record: document/job ids only.

## Checks at each checkpoint (T+1h, 4h, 12h, 24h, 48h)

| # | Check | Where / metric | Pass condition |
| --- | --- | --- | --- |
| 1 | Alarms | all alarms in `medilens-prod-ops`, esp. `alb-5xx-rate`, `alb-latency-p95`, `api-availability-burn-fast`, `api-availability-burn-slow`, `alb-unhealthy-targets` | none in ALARM; if one fired, its runbook was followed |
| 2 | api-availability | `HTTPCode_Target_5XX_Count` / `RequestCount` | within 99.5% target; budget consumed so far noted (`error_budget.py`) |
| 3 | api-latency | `TargetResponseTime` p95 | <= 300 ms (NFR-02) |
| 4 | Capacity | `ecs-api-running-below-desired`, `ecs-worker-running-below-desired`, `rds-cpu-high`, `rds-free-storage-low` | OK |
| 5 | Document processing | `jobs-queue-oldest-message-age`; `mart_doc_status` (needs_retake / rejected / failed rates, latency p50/p95) | document-processing SLO (95% within 2 min); failure rates reviewed, no unexplained spike |
| 6 | DLQ | `jobs-dlq-not-empty`, `api-events-dlq-not-empty` | 0 messages; any message is a ticket (pipeline-durability, `dlq-not-empty.md`) |
| 7 | AI cost per document | `mart_run_metrics.usd_per_doc` (`docs/data/metrics-mart.md`) | <= 0.10 USD/document (NFR-15); escalation rate watched per ADR-0003 (> 15% of pages is a trigger) |
| 8 | Budget alert | AWS budget notification. No budget resource was found in Terraform: confirm with cloud-devops-engineer before T0 | no alert; if none exists, record "no budget alert configured" |
| 9 | Support queue | ticket system: new / open by S1-S4, first-response times (`docs/support/plan.md`) | no S1/S2 unacknowledged beyond SLA; every `safety` ticket with the CSO |
| 10 | Safety | reports under `docs/support/safety-feedback-triage.md` | each acknowledged; no open class A/B item without a CSO decision |
| 11 | Security signals | GuardDuty / Security Hub new findings | none unreviewed |

## Record (left empty; fill during the real watch)

| Checkpoint | Time (ICT) | Operator | Checks 1-4 | Checks 5-7 | Check 8 | Checks 9-10 | Check 11 | Incidents / actions | Next owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T+1h | | | | | | | | | |
| T+4h | | | | | | | | | |
| T+12h | | | | | | | | | |
| T+24h | | | | | | | | | |
| T+48h | | | | | | | | | |

## Exit
At T+48h the SRE lead and release manager record: watch complete, or extend 24 h with reason. Hypercare then continues per `docs/support/hypercare-triage.md` (gate G5-H).

## Escalation
On-call SRE, release manager, then product manager. SEV levels per `docs/operations/slo.md`.

## Follow-up
Fold the results into the sprint report and the monthly ops report; add alarms or thresholds for any gap noted above (budget alert, AI cost per doc).
