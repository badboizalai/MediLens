# Runbook: v2 post-release watch (first 14 days after a CT release stage)

| Field | Value |
| --- | --- |
| Applies to | the first 14 days after each CT release stage (`ct_enabled` turned on for a new cohort, or raised to a new percentage) in prod. Day 0 = end of the stage's bake, recorded in the log below |
| Owner role | medilens-sre-operations (owner). Contributors: medilens-medical-imaging-engineer (CT intake), medilens-mlops-engineer (GPU, AI cost, drift), medilens-support-success (tickets), medilens-clinical-safety-officer (safety reports) |
| Dashboards | CloudWatch `medilens-prod-ops` (API, queues, DLQ, capacity), `medilens-prod-ai-cost` (cost/day, cache hit rate, escalation rate) |
| Related | `launch-watch-48h.md` (v1 pattern), `hypercare-triage.md`, `safety-feedback-triage.md`, `docs/mlops/drift.md`, `docs/operations/feature-flags.md`, `docs/gates/G5-H.md` |
| Status | KIT. Nothing has been observed yet. The log table is empty on purpose and must not be filled in advance |

## Rules
- Two named people per shift (`<sre-1>`, `<sre-2>`); hand over in writing. Owners below are blank until a human names them.
- Thresholds come from `docs/operations/slo.md`, the Terraform alarms and `drift.md`. Do not invent values. If a threshold is missing, write "no threshold defined" and ask the decision owner.
- Any failed check: follow the linked runbook. Flag rollback goes through the steps in section "Rollback triggers".
- No PHI, record content, file names or CT tag values in the log. Use job, document or ticket ids only. CT intake reports stable reason codes only.
- No diagnosis, measurement or prognosis content in any note (BR-042). The watch checks the system, not the medical findings.

## Roles

| Role | Responsibility in the watch | Name |
| --- | --- | --- |
| Watch lead (SRE) | Runs the daily checklist, owns the log, decides escalation | |
| Second SRE | Covers shifts, checks the alarms independently | |
| CT pipeline owner | Reads `ct_intake` rejection reasons and GPU queue, fixes intake issues | |
| MLOps owner | Cost per day, GPU cost, weekly drift report | |
| Support lead | Tickets tagged `CT`, weekly rejected-upload review, user feedback | |
| CSO | Same-day review of CT safety reports; decides class A/B | |
| Release manager | Decides whether to hold, roll back or go to the next stage | |

## Daily checklist (each day of the 14, business and weekend)

| # | Check | Where / metric | Pass condition | If it fails |
| --- | --- | --- | --- | --- |
| D1 | Alarms | All alarms in `medilens-prod-ops`; ops alarms per `alb-5xx-rate`, `alb-latency-p95`, `alb-unhealthy-targets`, `slo-burn-rate`, `dlq-not-empty`, `queue-oldest-message-age` | None in ALARM. Any alarm followed its linked runbook | Its runbook |
| D2 | CT intake rejections | `ct_intake` failures by reason code: `raw_key_missing`, `ct_invalid_series`, `ct_not_dicom`, `ct_empty_series`, `deid_*`, `ct_*` (zip rejects). Source: worker logs and metrics (the reason code is the only field to read) | No new reason code. The rejection rate has no unexplained rise against the previous day. Record counts only | Check the intake change log; open a ticket for the owner (medical-imaging) |
| D3 | GPU queue | GPU worker `backlog` and `idle` alarms in `infra/terraform/modules/gpu-worker`; queue depth and oldest message age for the CT job queue | Backlog alarm not in ALARM. No unbounded growth in oldest age. **Note:** the module's alarms are not linked to a runbook yet (confirm with cloud-devops) | Scale per gpu-worker config; if it cannot clear, ticket and SEV per `slo.md` |
| D4 | Cost per day | `ai-daily-budget` alarm (`medilens-prod-ai-daily-budget`, default 1 USD/day) and GPU spend (`medilens-prod-ai-cost`) | No budget alarm. If spend is above 3x the daily budget, follow `ai-cost-daily-budget.md` | Cost runbook; consider lowering the cohort |
| D5 | Support tickets tagged CT | Ticket queue, tag `CT`: new and open, by S1-S4 (`docs/support/plan.md`) | No S1/S2 unacknowledged beyond SLA. Every ticket tagged | Support lead escalates per `hypercare-triage.md` |
| D6 | Safety reports | Reports with the `safety` tag (`safety-feedback-triage.md`) | Each acknowledged the same business day and sent to the CSO the same day. No class A/B item without a CSO decision | Support lead escalates to the CSO, then the product manager |
| D7 | Security signals | GuardDuty / Security Hub new findings | None unreviewed | Route to medilens-security-engineer |
| D8 | Daily log | Section "Log" below | One row per day, even when all checks pass | Watch lead fills the missing row, marked "late" |

## Weekly checklist (once a week, after the drift job run)

| # | Check | Source | Pass condition |
| --- | --- | --- | --- |
| W1 | Drift job report | `ml/drift/drift_job.py` weekly report (`docs/mlops/drift.md`) | Exit code 0, or every alert has a recorded decision (rollback, re-baseline, or quality review). A missing signal counts as an alert |
| W2 | Rejected uploads mix | Weekly count of `ct_intake` reasons, by reason code, compared with last week | No new dominant reason. Any shift in mix is explained (new device, new source, bug) |
| W3 | User feedback | Tickets tagged `CT` and in-app feedback, grouped by theme (no record content) | Top themes recorded. Any wrong-location or wrong-severity theme goes to the CSO |
| W4 | Cost trend | `medilens-prod-ai-cost` weekly view | Cost per CT series within the NFR-15 limit (`docs/mlops/cost-dashboard.md`) |
| W5 | SLO trend | `slo.md`, same SLIs as daily | Not burning budget faster than the policy in `slo.md` |

## Escalation

| Trigger | Severity | Who |
| --- | --- | --- |
| Any alarm in ALARM on the CT path | Per `slo.md` | On-call SRE, then release manager |
| CT intake rejection rate or new reason code spike | SEV3, SEV2 if a whole cohort is blocked | CT pipeline owner, then SRE |
| Any safety report about wrong location, wrong severity or misleading text | Class per `safety-feedback-triage.md` | CSO same business day; CSO may raise the level |
| Security or privacy exposure | Immediate | medilens-security-engineer and DPO |
| Cost above 3x daily budget | SEV3 | MLOps owner and product manager |

## Rollback triggers and actions
Roll back the CT stage (turn the flag off) when one of these holds:
- A CT-related SEV1 or SEV2, or a class A/B safety report confirmed by the CSO.
- Rejection rate or GPU backlog clearly harms the other flows, and no fix is possible within the watch window.
- The weekly drift job shows a breach that is release-related (schema failure or correction rate, per `drift.md`).

How to turn it off: `ct_enabled` (and `ct_viewer_enabled` if the viewer is involved) are AppConfig flags. The flag change is made by PR in `infra/terraform/envs/prod/appconfig.tf`, then deployed with the existing AppConfig strategy (see `docs/operations/feature-flags.md`). While a deployment is in progress, `aws appconfig stop-deployment` reverts it. The flag is read by the API and the worker (`ct_enabled` mirrors `WORKER_CT_ENABLED`). Confirm the time this takes in a drill before relying on it: the documented path is a PR and a deploy, which is not a minute-scale switch. Record the start and end time in the log.

## Exit criteria (proposed; owner to confirm)
The watch closes after 14 days when all of these hold. The release manager and the SRE lead record the decision. Until a human confirms these, they are proposals only.
1. No CT-related S1 or S2 for 14 consecutive days.
2. SLOs met for the 14 days (`slo.md`), measured on prod.
3. Daily log complete: no missing day.
4. No open CT safety class A/B item. CSO decision recorded for each safety report.
5. Drift job: every alert has a recorded decision.
6. CT support backlog (S3 and above, tag `CT`) not growing week over week.
7. Cost within the agreed budget for the period.
8. Summary posted to `docs/support/hypercare-report.md` (or the stage-specific report) for gate G5-H.

If any criterion fails, extend the watch by 7 days with a reason, or hold the next stage. Do not move to the next stage on a partial pass.

## Log (left empty; fill during the real watch)

| Day | Date (ICT) | Operator | D1 alarms | D2 CT rejections | D3 GPU queue | D4 cost | D5 tickets | D6 safety | D7 security | Actions / incidents | Next owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | | | | | | |
| 2 | | | | | | | | | | | |
| 3 | | | | | | | | | | | |
| 4 | | | | | | | | | | | |
| 5 | | | | | | | | | | | |
| 6 | | | | | | | | | | | |
| 7 | | | | | | | | | | | |
| 8 | | | | | | | | | | | |
| 9 | | | | | | | | | | | |
| 10 | | | | | | | | | | | |
| 11 | | | | | | | | | | | |
| 12 | | | | | | | | | | | |
| 13 | | | | | | | | | | | |
| 14 | | | | | | | | | | | |

## Follow-up
- Fold the results into the sprint report and the G5-H evidence pack.
- Add the missing items found in the watch: a runbook link for the GPU alarms, a CT rejection-rate alarm if none exists, and a tested flag rollback time.
