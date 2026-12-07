# Sprint 25 Report

Sprint dates: plan weeks 49-50 (`docs/plan/project-plan.en.md`, sprint table row S25: "FHIR export, v2 hardening, CT clinical validation") | PRs checked 2026-12-04 with `gh pr list --state merged --search "merged:>=2026-12-04"` and `gh pr view` (Run 9, AI-run sprint) | Owner: PO/PM | Status: Draft (8 of 8 tracker rows merged, final Run 9 list; the v2 readiness review is NOT READY; the clinical validation is a protocol kit only)

## Goal
Deliver the FHIR R4 export, the delta pentest scope, the GPU load-test script, DR drill 2 kit, v2 user and support docs, and the CT clinical validation protocol. Met: partly. Code and docs are merged. The clinical validation has not run, the pentest has not run, and the v2 readiness review (S25-T248, #321) is merged and records NOT READY.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S25-T241 | FHIR R4 export Bundle per profile (API) | #304 | merged |
| S25-T242 | Delta pentest scope for v1.5 and CT | #291 | merged; scope only, no test run |
| S25-T243 | CT clinical validation protocol, 20 cases (kit) | #311 | merged; the 20-case validation has not been run |
| S25-T244 | GPU CT pipeline load-test script | #299 | merged; not run |
| S25-T245 | DR drill 2 and game-day kit | #300 | merged; drill not run |
| S25-T246 | v2 (CT) user docs, VI and EN | #303 | merged |
| S25-T247 | Support KB v2 and CT support scripts | #305 | merged |
| S25-T248 | v2 readiness review, NOT READY | #321 | merged |

## Not delivered / carried over
- R9-F4 (add `tools/tests`, `tools/finops`, `ml/eval/golden-ct` to pytest testpaths): merged in #313.
- R9-F5 (`CT_PRESIGN_TTL_SECONDS` 3600 vs SEC-DP-05 5 min, from #291): closed as a false positive. The CT part-URL TTL is a documented exception and stays as documented; #315 has the pentest scope test it.

## Human-only open items
- Run the 20-case CT clinical validation with clinicians (S25-T243 protocol). Not started.
- Run the delta pentest against the v1.5 and CT scope (S25-T242). Not started.
- Run the GPU pipeline load test on real hardware and the DR drill 2 game day (S25-T244, S25-T245). Not run.
- Review of the v2 user docs and support scripts by the CSO and the technical writer before publication.

## Top risks
Taken from [risk-register.md](../risk-register.md).

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R22 | CT pipeline slips v2.0 | 12 | Clinical validation not run; readiness review merged as NOT READY (#321) | Re-plan at S26. Owner: medical-imaging-engineer, PO |
| R38 | AppConfig reader not wired | 12 | Reader merged in #287 (R9-F2b); flags still default OFF | Verify flag reads before any change. Owner: cloud-devops-engineer, backend-engineer |
| R01 / R16 | CT content shown to users before CSO review | per register | Validation protocol merged, not run | Keep flags OFF. Owner: clinical-safety-officer |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 8 of 8 tracker rows merged | S24: 7 of 8 | n/a |
| Merged PRs, sprint-tagged | 8 (#291, #299, #300, #303, #304, #305, #311, #321) | S24: 7 | n/a |
| Clinical validation cases run | 0 of 20 | n/a | 20 |
| GPU pipeline load test | n/m (script merged, not run) | n/a | n/a |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective. The retro is a human activity and did not happen.

## Learned
- Protocols and runbooks are merged. None of them has been run. A kit is not evidence until a human executes it.
- Security gaps found in review (R9-F5) need a follow-up PR, not a note in the report.
