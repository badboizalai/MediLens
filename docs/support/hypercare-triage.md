# Hypercare daily triage

Owner: medilens-support-success. Status: KIT; no day has been run. Support model: [plan.md](plan.md). Macros: [macros.md](macros.md). Safety path: [safety-feedback-triage.md](safety-feedback-triage.md). Ops side: `docs/runbooks/launch-watch-48h.md`.
Hypercare runs 4 weeks after launch (plan.md section 6). Roles are placeholders: support lead `<support-lead>`, CSO `<cso-name>`, SRE `<oncall-sre>`. No PHI, record content or real names in any log.

## Daily routine (business days, ICT)

| Time | Step | Inputs | Output |
| --- | --- | --- | --- |
| By 09:30 | SRE sync (15 min) | `medilens-prod-ops` dashboard, alarms in the last 24 h, queue/DLQ | known incidents list |
| By 10:00 | Triage all new tickets | ticket queue, in-app feedback, email | every ticket tagged and routed |
| 10:30 | Safety review | tickets tagged `safety` | CSO acknowledges each (same business day) |
| 14:00 | Second pass | tickets opened since 10:00, S1/S2 clocks | no unacknowledged S1/S2 |
| 17:00 | Daily log | the above, KB gaps | log entry (template below) published |

## Tagging
Every ticket gets a severity S1-S4, one category from `.claude/skills/medilens-support-success/references/ticket-taxonomy.md`, and the flags `safety` / `privacy` / `security` where they apply. Add `kb-gap` when no article answers it and `release-related` when it began after launch. Summaries contain no personal data.

## Severity and escalation
- S1 and S2 definitions and response times: `safety-feedback-triage.md` section 4 (S1 first response 1 h; S2 4 h). Support never lowers a level.
- S1 or S2: tell the support lead at once, post to the incident channel, notify SRE if it looks like an outage (SEV rules in `docs/operations/slo.md`) and the product manager. S1/S2 fixes use the hot-fix branch.
- Unacknowledged past the limit: support lead escalates to the CSO or DPO, then the product manager.

## Safety, privacy, security path
Follow the decision tree in `safety-feedback-triage.md`: emergency signs -> macro M2; medical-advice request -> macro M1 (BR-042, never interpret); wrong region/side/severity, misleading text or missing finding -> CSO (macro M3) and QA; another person's data or a leak -> security engineer and DPO immediately; consent/export/delete -> DPO. If unsure between a product bug and safety, treat as safety. A `safety` ticket closes only with the CSO conclusion (section 5 there).

## Daily log template (copy per day; leave blank until real)

| Field | Value |
| --- | --- |
| Date / hypercare day (1-28) | |
| Tickets new / closed / open (S1 / S2 / S3 / S4) | |
| First response p90 vs SLA; oldest open ticket age | |
| `safety` tickets (ids) and CSO status | |
| `privacy` / `security` tickets (ids) | |
| Top 3 themes; `kb-gap` articles needed | |
| SLO status from SRE (availability, latency, document processing) | |
| Open S3 backlog count (vs previous day) | |
| Actions for tomorrow, owner | |
| Written by | |

## G5-H exit metrics
From plan.md section 6; recorded by Support and SRE, approved by QC. Track daily; decide at day 14 or later and at week 4 (gate G5-H in `docs/plan/project-plan.en.md`).

| Metric | Exit condition | Where |
| --- | --- | --- |
| New S1/S2 | none for 14 consecutive days | daily log |
| SLOs | met for 14 days | SRE; `docs/operations/slo.md` |
| Open S3 backlog | not growing week over week | daily log |
| Safety class A/B items | none open | CSO |
| KB coverage | top 10 questions answered | KB |

Do not declare a condition met without the underlying log entries.
