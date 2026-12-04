# Sprint 26 Report

Sprint dates: plan weeks 51-52 (`docs/plan/project-plan.en.md`, sprint table row S26: "Release v2.0 + year-1 closure", gate G6) | PRs checked 2026-12-04 with `gh pr list --state merged --search "merged:>=2026-12-04"` and `gh pr view` (Run 9, AI-run sprint) | Owner: PO/PM | Status: Draft (5 of 8 tracker rows merged; v2.0 is not released; G6 evidence not ready)

## Goal
Plan the v2.0 release and the year-1 closure: canary release plan, post-release watch runbook, decommission plan, lessons learned, and the year-2 maintenance plan and roadmap draft. Met: partly. The planning and closure documents are merged. The release has not happened, and the closure report, portfolio case study and G6 evidence pack are not started.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S26-T251 | v2 CT canary release plan | #306 | merged; plan only, no canary run |
| S26-T252 | Post-release watch runbook | #307 | merged; not exercised |
| S26-T253 | Year-1 lessons learned | #308 | merged |
| S26-T255 | Decommission plan | #310 | merged; not executed |
| S26-T256 | Year-2 maintenance plan and roadmap draft | #309 | merged; draft |

## Not delivered / carried over
- S26-T254 closure report, baseline vs actuals from git and PR history: todo, not started. Planned as a late item.
- S26-T258 portfolio case study (no fabricated metrics): todo, not started.
- S26-T259 G6 evidence pack (NOT READY expected): todo, not started.
- v2.0 release itself: not done. No canary, no production deploy of CT features in this run.

## Human-only open items
- Gate G6 decision and go/no-go for v2.0: human decision with evidence from S25 and S26.
- Clinical validation results (S25-T243) and CSO sign-off on CT display: required before any canary.
- Pentest result for the v2 scope: required before release sign-off.
- DR drill 2 and GPU load test results: required before release.
- Approval of the year-2 maintenance plan and roadmap draft by the product owner and stakeholders.
- Retro for year 1 with the team: not held.

## Top risks
Taken from [risk-register.md](../risk-register.md).

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R22 | CT pipeline slips v2.0 | 12 | v2.0 release not done; G6 evidence not ready | Re-plan in year 2 roadmap. Owner: PO |
| R28 | Terraform written but not applied | 12 | Decommission and canary plans exist as docs only | Human-run plan review before any apply. Owner: cloud-devops-engineer |
| R45 | TotalSegmentator weights licence (LIC-015) unverified | 12 | No change recorded in this run | Owner: regulatory-privacy-officer, data-curator |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 5 of 8 tracker rows merged (T254, T258, T259 not started) | S25: 7 of 8 | n/a |
| Merged PRs, sprint-tagged | 5 (#306, #307, #308, #309, #310) | S25: 7 | n/a |
| v2.0 released | No | n/a | Yes (per plan, S26) |
| Closure report baseline vs actuals | n/m (T254 not started) | n/a | n/a |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective. The year-1 retro is a human activity and did not happen. The year-1 lessons learned (#308) are an input for that retro, not a replacement for it.

## Learned
- Closure documents written by agents need a human owner before they are used for decisions.
- Planning docs for year 2 are drafts until the product owner accepts them.

## Year 1 summary (from the tracker)
- Run 9 merged 31 PRs on 2026-12-04 (#246, #282–#311), covering S23–S26 tasks and the R9 carry-over items.
- The gap between "merged" and "run" is the main open item: kits for validation, pentest, DR drill, GPU load test and canary are merged but not executed.
