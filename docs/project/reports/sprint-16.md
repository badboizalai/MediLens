# Sprint 16 Report

Sprint dates: plan weeks 31-32 (`docs/plan/project-plan.en.md` §5.1, sprint row "Release v1.0", gate G4; day numbers not re-checked in this run) | PRs checked 2026-12-03 with `gh pr view` / `gh pr list` (Run 7, AI-run sprint) | Owner: PO/PM | Status: Draft (G4 is NOT READY; no release, no Go/No-Go held)

## Goal
Prepare release v1.0: launch checklist and comms plan, release notes and landing copy, prod smoke test and final regression record, canary and 48-hour watch runbooks, and the G4 evidence pack. Met: partly. Every S16 row has a merged PR, but all are drafts or kits. The release gate is NO-GO. The release itself is human-only.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S16-T151 | Launch checklist, small comms plan | #211 | merged; checklist boxes unchecked |
| S16-T154 | Go/No-Go minutes template | #211 | merged (same PR as T151); decision PENDING, no meeting held |
| S16-T152 | Prod smoke-test script and final regression record | #216 | merged; only `tests` (122 passed) and the smoke stub (5 passed) ran; web, authz, E2E, a11y, k6 and DAST not run |
| S16-T153 | Release notes v1.0 and landing-page copy (claims_lint pass) | #209 | merged; DRAFT, regulatory approval pending |
| S16-T155 | Canary plan, 48 h watch runbook, hypercare daily triage runbook | #204 | merged; kit only. Canary is CodeDeploy 10% then 100% after 5 min; the 5/25/100 steps are not implemented |
| S16-T160 | G4 evidence pack (NOT READY) | #222 | merged; AI prepares evidence only |
| R7-F9 (Run 7) | User guide describes the shipped Settings › Privacy | #219 | merged |

## Not delivered / open at report time
| Item | PR | State checked 2026-12-03 |
| --- | --- | --- |
| Release gate GO (RG-01 to RG-21) | n/a | NO-GO: 12 of 21 FAIL, 10 blocking (`docs/qa/readiness-v1.md`, #221) |
| Final regression on the release candidate (staging) | n/a | not run; only the local suites above |

Note for QC: `docs/gates/G4.md` row 6 (#222) cites "14 of 21 FAIL, 11 blocking". That is the figure from before the R7-F7 re-run (#221). The current figure is 12 of 21 FAIL, 10 blocking. The G4 pack is owned by qc-release, so this report does not edit it.

## Human-only open items
- Go/No-Go meeting and minutes (D154, human decision).
- Real canary to 100% on prod, and the 48-hour watch (D155, D156). Nothing is deployed to prod.
- Sign-offs: G0-R, G1-D, G2 (REG, data-curator, PM and QC); G2-CS (CSO); G3 and G3-P (security lead; pentest not run).
- DPO and legal sign-offs on terms, privacy notice, consent and DPIA. OTIA filing decision.
- Release notes and landing copy approved by REG (claims review).
- Post-launch retro with owners and dates (D158 and after).

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.5.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R01 | Users mistake illustrations for diagnosis | 15 (red) | Unchanged; release copy (#209) is DRAFT and has no regulatory approval | Human claims review of release copy. Owner: regulatory-privacy-officer, technical-writer |
| R34 | Gate evidence cites stale or unmerged work | 6 | Status: G4 row 6 is stale (14 of 21 vs 12 of 21) | QC re-issues G4 with the current readiness numbers. Owner: qc-release |
| R38 | AppConfig reader not wired | 12 | New in v0.5 | The G4 row "AI kill switch tested" depends on it. Owner: cloud-devops, backend |
| R39 | New Units inert until worker and LOINC lists are extended | 12 | New in v0.5 | Owner: solution-architect |
| R18 | No confirmed clinician to sign G2-CS | 16 (red) | Unchanged | Blocks G4 row 8. Owner: clinical-safety-officer |
| R28 | Terraform written but not applied | 12 | Status: more unapplied modules (#195, #199) | Human plan review before any apply. Owner: cloud-devops |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 6 of 6 S16 tracker rows have a merged PR; all kits or drafts; 0 release activities | S15: 5 of 5 | n/a |
| Merged PRs, sprint-tagged | 5 (#204, #209, #211, #216, #222) | S15: 5 | n/a |
| Release gate (RG-01 to RG-21) | NO-GO: 12 of 21 FAIL, 10 blocking (#221) | n/a | GO |
| Final regression | Local only: tests 122 passed, smoke stub 5 passed | n/a | full suite on staging |
| Production canary | n/m (not run) | n/a | 100% |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. The launch retro is post-launch and has not happened.

Proposed carry-over actions for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Re-issue G4 with the current readiness numbers (12 of 21, 10 blocking) | qc-release | before the Go/No-Go meeting |
| Run the full regression on staging, not the local stub | qa-engineer | before G4 |
| Name the clinician for G2-CS | clinical-safety-officer | before G4 |

## Learned
- Launch kits are not launch evidence. The G4 pack had to be checked against the newest release gate run.
- The canary config (CodeDeploy 10%, then 100%) does not match the 5/25/100 steps in the runbook. Align the runbook and the deploy config before the canary is run.
