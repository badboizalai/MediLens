# Sprint 18 Report

Sprint dates: plan weeks 35-36 (`docs/plan/project-plan.en.md` §5.1, sprint row "Anatomy template library + opt-in data donation", gate G5-H; day numbers not re-checked in this run) | PRs checked 2026-12-03 with `gh pr view` / `gh pr list` (Run 7, AI-run sprint) | Owner: PO/PM | Status: Draft (G5-H pack not created; no CSO review held)

## Goal
Add the anatomy template library (male, female, child), organ status (resected or transplanted), device glyphs (stent, pacemaker, implant), the opt-in data-donation consent and pipeline, and the special-anatomy test set and CSO kit. Met: partly. Six of nine S18 rows are merged. The special-anatomy test set and the G5-H pack have no PR. The CSO review kit is in an open PR.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S18-T171 | Spec: sex and age templates, organ status, device glyphs | #207 | merged; backend enums from T174 win over the spec |
| S18-T172 | Male, female and child templates; hideable meshes; stylised implant, stent and pacemaker glyphs | #208 | merged; 2 review rounds; stylised glyphs, not clinical device models |
| S18-T173 | Viewer: height and weight scaling, hidden resected organs, region tree, templates and glyphs | #228 | merged; 2 review rounds; ProfileBodyViewer mounted (was dead code in round 1) |
| S18-T174 | organ_status, devices and variants on the profile (migration 0014, API) | #220 | merged; not deployed |
| S18-T175 | Data-donation opt-in consent text and withdrawal | #215 | merged; DPO confirms "trained models not retrained" (C3 undecided) |
| S18-T176 | Donation pipeline: de-identification, random-sample check, dataset registry, withdrawal excludes from next version | #225 | merged; free text kept after rule-based redaction (see R37) |

## Not delivered / open at report time
| Item | PR | State checked 2026-12-03 |
| --- | --- | --- |
| S18-T177 Special-anatomy test set (30 synthetic) and visual regression | none | todo |
| S18-T178 CSO review kit for each anatomy deviation display | #235 | OPEN; in-progress |
| S18-T180 G5-H evidence pack (NOT READY) | none | todo |

## Human-only open items
- CSO review of the anatomy display kit (T178, #235) and the sign-off (D178).
- CSO review of the hazard rows for organ status and devices (`safety/hazard-log.csv`).
- DPO decision on donation free text (R37) and on whether trained models are retrained from donated data (consent C3).
- Clinical validation of the anatomy display with clinicians (R27).

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.5.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R37 | Donation free text may keep names after rule-based redaction | 15 (red) | New in v0.5 | Decide: drop free text until NER-based redaction exists. Owner: regulatory-privacy-officer, security, data-curator |
| R16 | Alarming visuals for cancer and metastasis (and now resected or implanted organs) | 12 | Status: organ status and device glyphs add new visuals | CSO review kit (#235) before display. Owner: ux-ui, clinical-safety-officer |
| R10 | Laggy 3D viewer on weak devices | 12 | Status: three new templates add mesh size; FPS not measured | Measure on a test device. Owner: frontend |
| R09 | 3D assets or datasets violate licences | 9 | Status: ATTRIBUTION.md updated with templates (#208) | Check each new mesh has a recorded licence. Owner: 3d-artist |
| R27 | Clinical validation and usability not run | 16 (red) | Unchanged | Human-run sessions. Owner: clinical-safety-officer, ux-ui |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 6 of 9 S18 tracker rows merged; 1 kit PR open (#235); 2 rows no PR | S17: 8 of 8 | n/a |
| Merged PRs, sprint-tagged | 6 (#207, #208, #215, #220, #225, #228) | S17: 9 | n/a |
| Special-anatomy test set | 0 of 30 synthetic cases (T177 not started) | n/a | 30 |
| Viewer frame rate on test device | n/m | n/a | 30 FPS or more (R10) |
| Review rounds per PR | #208: 2, #228: 2, others 1 (per tracker) | n/a | n/a |
| Cloud + LLM cost (USD) | n/a | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective.

Proposed carry-over actions for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Review and merge or close #235 (CSO kit) | clinical-safety-officer, PO/PM | before any anatomy display is shown to a user |
| Write T177 (30 synthetic cases) and the visual regression | qa-engineer | S19 planning |
| Create the G5-H pack, marked NOT READY where human items remain | qc-release | S19 planning |
| DPO decision on donation free text | regulatory-privacy-officer | before the first donation is accepted |

## Learned
- The viewer component was built and tested but not mounted in round 1 (#228). Check that each new viewer is on a real page before counting it as delivered.
- A donation pipeline is only as good as its text redaction. Rule-based redaction is not enough for free text.
