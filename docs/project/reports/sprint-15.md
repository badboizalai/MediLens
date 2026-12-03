# Sprint 15 Report

Sprint dates: plan weeks 29-30 (`docs/plan/project-plan.en.md` §5.1, sprint row "Closed beta with 10-20 people"; day numbers not re-checked in this run) | PRs checked 2026-12-03 with `gh pr view` / `gh pr list` (Run 7, AI-run sprint) | Owner: PO/PM | Status: Draft (no beta has run; no gate held)

## Goal
Prepare the closed beta: beta plan and success criteria, participant consent, onboarding and safety-feedback triage, on-call and alert test, product dashboard SQL. Met: partly. All five S15 rows have a merged PR, but these are kits and code. No participant was recruited and no beta has run. The beta is human-only (D141, D145, D146, D148).

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S15-T141 | Beta plan, success criteria, participant consent VI/EN | #198 | merged; kit only, "PLAN ONLY"; consent is DRAFT |
| S15-T142 | AppConfig feature flags, prod config, cost budget with 80% alert | #199 | merged; Terraform not applied; apps do not read AppConfig yet (reader and IAM follow-up open); budget alerts go to email |
| S15-T143 | Beta onboarding, feedback channel, safety-feedback triage template | #197 | merged; kit only; CSO to confirm S1/S2 definitions |
| S15-T144 | On-call schedule template and end-to-end alert test script (dry-run default) | #201 | merged; template has placeholders, no named rota |
| S15-T149 | Product dashboard SQL: activation, North Star, retention on the metrics mart | #203 | merged; `analytics.product_events` has no loader yet (R7-F8, todo) |

### Run 7 follow-ups merged in this window (not sprint-tagged)
| Task | Item | PR |
| --- | --- | --- |
| R7-F1 | BYPASSRLS guard for knowledge ingest, events consumer and worker DB clients | #202 |
| R7-F2 | Audit UNIQUE seq side table and daily head anchor in S3 Object Lock | #205 |
| R7-F3 | a11y route for Settings › Privacy and per-page titles | #194 |
| R7-F4 | HZ-019 control text reflects the implemented consent gate | #193 |
| R7-F5 | Prod burn-rate alarms and green target-group alarm (Terraform, not applied) | #195 |
| R7-F6 | DR runbook deletion-protection step and privacy macros | #212 |
| R7-F7 | Release gate re-run with coverage and i18n evidence | #221 |
| R7-F10 | Data catalog check handles definer migrations; donation tests in CI | #226 |

## Not delivered / open at report time
| Item | PR | State checked 2026-12-03 |
| --- | --- | --- |
| R7-F8 loader for `analytics.product_events` | none | todo; the dashboard in #203 has no data source |
| Closed beta run (D141 recruit, D145 week-1 feedback, D146 fixes) | none | not run; human |

## Human-only open items
- Recruit 10-20 beta participants and run D0-D14. Nothing is recruited.
- Week-1 feedback review and beta bug fixes (D145, D146).
- CSO review of beta safety reports (D148). CSO confirmation of S1/S2 definitions (#197).
- Legal and DPO review of the beta consent texts (#198, DRAFT).
- Terraform plan review and apply for AppConfig, budget and burn-rate alarms (#195, #199). Nothing applied.

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.5.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R27 | Clinical validation and usability not run | 16 (red) | Unchanged | Human-run sessions before any gate cites them. Owner: clinical-safety-officer, ux-ui |
| R18 | No confirmed clinician to sign G2-CS | 16 (red) | Unchanged | Name the clinician before the beta. Owner: clinical-safety-officer |
| R28 | Terraform written but not applied | 12 | Status: #195, #199 add unapplied modules | Plan review before any apply. Owner: cloud-devops |
| R38 | AppConfig reader not wired (new in v0.5) | 12 | New | Wire the reader before the AI kill switch is tested. Owner: cloud-devops, backend |
| R37 | Donation free text may keep names (new in v0.5, from S18 work) | 15 (red) | New | Decision before any donation intake. Owner: regulatory-privacy-officer, security |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 5 of 5 S15 tracker rows have a merged PR; 0 of 1 beta activity (human) | S14: 8 of 10 | n/a |
| Merged PRs, sprint-tagged | 5 (#197, #198, #199, #201, #203) | S14: 9 | n/a |
| Run 7 follow-ups merged in window | 8 (#193, #194, #195, #202, #205, #212, #221, #226) | n/a | n/a |
| Beta participants recruited | 0 | n/a | 10-20 (plan) |
| Beta metrics (M1-M14) | n/m (no beta) | n/a | per success criteria |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |
| Review rounds per PR | n/m for this sprint's report; tracker shows 1 round for each S15 PR | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective. No beta retro exists.

Proposed carry-over actions for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Decide the donation free-text policy before any intake (R37) | regulatory-privacy-officer, security | before the first donation is accepted |
| Build the R7-F8 loader or mark the dashboard as "no source" in the product dashboard doc | data-engineer, backend | S16 planning |
| Confirm recruitment of beta participants and the beta start date | PO/PM | before D141 |

## Learned
- Kits are not evidence of the activity. The beta plan, consent and onboarding are merged, and the beta still has not run.
- Code merged with "not applied" status (Terraform, AppConfig) needs its own row in the risk register. This report keeps R28 open for it.
