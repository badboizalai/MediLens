# Sprint 17 Report

Sprint dates: plan weeks 33-34 (`docs/plan/project-plan.en.md` §5.1, sprint row "Hypercare + digital record import (PDF, DOCX, FHIR)"; day numbers not re-checked in this run) | PRs checked 2026-12-03 with `gh pr view` / `gh pr list` (Run 7, AI-run sprint) | Owner: PO/PM | Status: Draft (hypercare has not started; no real traffic)

## Goal
Add digital record import without OCR or LLM where possible (text-layer PDF, DOCX, FHIR R4 Bundle), wire it into intake and the upload API, merge the source-conflict rule (BR-044), and prepare the AI cost view and the error-budget review. Hypercare runs after launch and is human-only. Met: yes for the code scope. All eight S17 tracker rows have a merged PR. Hypercare has not run.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S17-T161 | RICE backlog v1.5 (`rice_score.py`) | #217 | merged; prioritisation, not a commitment |
| S17-T162 | Text-layer PDF importer that skips OCR (BR-045) | #200 | merged; malformed PDF falls back to OCR (decided in T165 wiring) |
| S17-T163 | DOCX importer; rejects macros, OLE/ActiveX, external rels, zip bombs | #196 | merged |
| S17-T164 | FHIR R4 Bundle importer (Condition, Observation, Procedure; no LLM) | #206 | merged; interpretation and dates dropped by design |
| S17-T165 | Importers wired into intake and pipeline, API content-type allowlist, malicious-file tests | #218, #229 | merged (stacked); non-cardiology or lab-only FHIR bundles use the LLM fallback |
| S17-T166 | Source-conflict merge: record > image-derived > patient-reported, with warning (BR-044) | #210 | merged; compares organ family only, so false-positive warnings are possible |
| S17-T167 | AI cost dashboard: USD per document, cache hit, escalation rate, daily budget alarm | #213 | merged; EMF metrics are parsed only if the gateway logs bare JSON (unverified) |
| S17-T169 | First error-budget review (pre-launch) | #214 | merged; pre-launch, no production data |
| R7-F12 (Run 7) | Web upload accepts DOCX and FHIR JSON (extension to type) | #232 | merged |

## Not delivered / open at report time
| Item | PR | State checked 2026-12-03 |
| --- | --- | --- |
| Real hypercare tickets and daily triage | n/a | not started (depends on launch) |
| Staging check of the EMF metrics and the AI cost dashboard | n/a | not run; needs a staging gateway log |

## Human-only open items
- Hypercare: daily triage with real tickets (D157, D168, D179). Nothing has been triaged.
- Staging verification that EMF metrics arrive (#213).
- Medical and CSO review of the conflict warning and the rule that superseded findings are never hidden (#210, CSO kit).
- DPO check that the fallback provider for FHIR and lab-only bundles stays within the consent given (#218, #229, #227 note).

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.5.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R05 | Poor OCR on handwriting and bad photos | 15 (red) | Status: text-layer import reduces OCR use for digital files only | Unchanged score; measure on the real photo set. Owner: ai-ml |
| R11 | Wrong region or side, including conflict false positives | 12 | Status: #210 compares organ family only | Add laterality test before the warning is shown to users. Owner: ai-ml, frontend |
| R36 | EMF metrics unverified (new in v0.5) | 9 | New | Verify a real EMF log line in staging. Owner: mlops-engineer, sre-operations |
| R37 | Donation free text may keep names (S18 work, noted here) | 15 (red) | New | Owner: regulatory-privacy-officer, security |
| R24 | Safety signals from users missed after launch | 10 | Unchanged; hypercare triage runbook #204 is merged | Owner: support-success |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 8 of 8 S17 tracker rows have a merged PR (T165 as two PRs) | S16: 6 of 6 | n/a |
| Merged PRs, sprint-tagged | 9 (#196, #200, #206, #210, #213, #214, #217, #218, #229) | S16: 5 | n/a |
| Import tests | Worker and API malicious-file tests merged in #196, #200, #206, #218, #229; pass counts not recorded in this report | n/a | all pass in CI |
| Open S1/S2 bugs | n/m (no bug query run for this report) | n/a | 0 |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | budget |
| Hypercare tickets, triage time | n/m (not started) | n/a | per support SLA |
| Review rounds per PR | 1 round for most PRs; #217 (2) per tracker | n/a | n/a |

## Retro
Not held. Hypercare has not started and no retro exists.

Proposed carry-over actions for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Verify EMF metrics with a real gateway log in staging (R36) | mlops-engineer | before the first AI cost review |
| Add a laterality test to the conflict warning (#210) | ai-ml | S18 planning |
| Confirm the import fallback path with the DPO (#227 and #218 notes) | regulatory-privacy-officer | before any digital import is offered to users |

## Learned
- Importers that skip OCR and the LLM are safer by design, but only the malicious-file tests show that the guards work. Keep those tests in CI.
- A dashboard built on an unverified log format shows zero or nothing without an error. A staging check is the only proof.
