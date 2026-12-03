# Sprint 19 Report

Sprint dates: plan weeks 37-38 (`docs/plan/project-plan.en.md` §5.1, sprint row "Respiratory and Nephrology-Urology Units + full model cascade"; day numbers not re-checked in this run) | PRs checked 2026-12-03 with `gh pr view` / `gh pr list` (Run 7, AI-run sprint) | Owner: PO/PM | Status: Draft (two PRs open; no real-model run)

## Goal
Add two clinical Units (respiratory, and kidney-urology) end to end: configs and schemas, terminology mappings, region tree and meshes, viewers, extraction prompts with synthetic golden sets, and a model registry with an AppConfig fallback switch. Met: partly. Five of six tracker rows are merged. The extraction prompts and golden sets (T184) are still in an open PR. The new Units are not yet live in the worker.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S19-T181 | Respiratory and kidney-urology unit configs and schemas | #223 | merged; inert until the worker `UNITS` list and the LOINC unit enum are extended (NFR-12 is not yet true) |
| S19-T182 | Lung lobes and ureters in the region tree and meshes | #231 | merged; new mesh licence and attribution to be checked (R09) |
| S19-T186 | Model registry and AppConfig fallback provider switch | #227 | merged; fallback reader swallows errors silently (review note; warning to add) |
| S19-T187 | Respiratory and kidney-urology unit viewers | #234 | merged |
| S19-T188 | Respiratory and kidney terminology mappings | #224 | merged; ICD-10 J and N codes not added (LIC-002 licence gate) |

## Not delivered / open at report time
| Item | PR | State checked 2026-12-03 |
| --- | --- | --- |
| S19-T184 extraction prompts and synthetic golden sets | #233 | OPEN |
| R7-F11 catalog entries for 26 uncatalogued columns (Run 7 carry-over) | #230 | OPEN; merge main, keep the #226 parser |

## Human-only open items
- Real-model evaluation of the new Unit prompts and golden sets. Needs provider access and real corrections (D147). Every current figure is synthetic.
- CSO clinical review of the two new Units (region names, wording, any finding display).
- LIC-002: decision on ICD-10 Vietnam MoH codes (J and N) before any mapping is added.
- Extend the worker `UNITS` list and LOINC unit enum (code), so the Units are usable without a code change in other places.

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.5.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R39 | New Units inert until worker and LOINC lists are extended (new in v0.5) | 12 | New | Make the worker unit list config-driven, or document each manual step. Owner: solution-architect, data-engineer |
| R40 | ICD-10 licence gate LIC-002 blocks J and N codes (new in v0.5) | 9 | New | Licence decision before any mapping. Owner: regulatory-privacy-officer, clinical-informaticist |
| R26 | AI quality metrics are synthetic-only | 16 (red) | Unchanged; new golden sets are synthetic | Label each metric as synthetic with n. Owner: ai-ml |
| R11 | Wrong region or side | 12 | Unchanged; new Unit mappings need the laterality tests | Owner: ai-ml, frontend |
| R04 | LLM hallucination | 16 (red) | Unchanged; no real model run on new prompts | Owner: ai-ml |
| R38 | AppConfig reader not wired | 12 | Status: the fallback switch (#227) needs the reader to work in runtime | Owner: cloud-devops, backend |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 5 of 6 tracker rows merged; T184 PR open | S18: 6 of 9 | n/a |
| Merged PRs, sprint-tagged | 5 (#223, #224, #227, #231, #234) | S18: 6 | n/a |
| Synthetic golden set | 0 merged (T184 open) | n/a | per T184 |
| Region accuracy, new Units | n/m (no real or synthetic run on the new Units) | n/a | 0.85 (R11) |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective.

Proposed carry-over actions for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Review and merge or close #233 (prompts and golden sets) | ai-ml, PO/PM | S20 planning |
| Review and merge or close #230 (catalog entries) | data-engineer | S20 planning |
| Decide LIC-002 (ICD-10 J and N) | regulatory-privacy-officer | before any Unit maps to ICD-10 |
| Make the worker unit list config-driven (NFR-12) | solution-architect, backend | S20 planning |

## Learned
- A new Unit is a set of config, schema, mapping, viewer and prompt pieces. Each one must be wired in its own place, or the Unit looks merged but does nothing (R39).
- Licence-gated codes are easy to forget. Keep the gate in the register, not only in one PR note.
