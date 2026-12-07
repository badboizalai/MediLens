# Sprint 23 Report

Sprint dates: plan weeks 45-46 (`docs/plan/project-plan.en.md`, sprint table row S23: "Registration to the template + linking CT reports") | PRs checked 2026-12-04 with `gh pr list --state merged --search "merged:>=2026-12-04"` and `gh pr view` (Run 9, AI-run sprint) | Owner: PO/PM | Status: Draft (8 of 8 tracker rows merged, final Run 9 list; all CT features behind flags OFF)

## Goal
Register synthetic CT volumes to the body template, add template vs personal-anatomy compare mode, link CT radiology-report findings to the personal mesh, and prepare the CSO and UX review kits. Met: yes for the engineering scope. Landmarks, registration, the compare mode, the findings link and the registration chain and compare-mode visual tests (S23-T228, #316) are merged. The reviews remain human-only. Nothing is shown to users: every CT view stays behind a flag that is OFF by default, and every CT view carries the "illustration, not a radiology read" label (BR-042).

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S23-T221 | Landmark points on synthetic CT label volumes | #283 | merged |
| S23-T222 | Rigid/affine/TPS landmark registration with TRE metric | #286 | merged; TRE figure on the synthetic reference set is not recorded in this report |
| S23-T223 | Template vs personal-anatomy compare mode (flag OFF) | #296 | merged; mounted in the CT mesh panel by R9-F6 (#314) |
| S23-T224 | CT report findings linked to the personal mesh as `image_derived` | #302 | merged |
| S23-T225 | CT radiology-report extraction prompt and synthetic golden set | #285 | merged |
| S23-T226 | CSO display-review kit for CT views | #292 | merged; the review itself is not done |
| S23-T227 | CT viewer usability-test kit | #289 | merged; no usability session run |
| S23-T228 | Registration chain tests and compare-mode visual tests | #316 | merged |

## Not delivered / carried over
- R9-F6 (mount CompareView in CtMeshPanel): merged in #314.
- R9-F7 (authz matrix rows for the CT-findings route and FHIR export, and web i18n for `ct_illustration_not_radiology_read`): merged in #312.
- PM follow-up (not edited here): the risk register still lists R44 (DICOM series reader blocked) as open, but PR #246 (S21-T202) merged in Run 9. The PM should close R44 in the register.
- Registration error on real patient anatomy: not measured. Only synthetic reference data was used.

## Human-only open items
- CSO review of CT display (S23-T226 kit) before any CT view is shown to a user or any flag is turned on.
- Usability test sessions for the CT viewer (S23-T227 kit): not run.
- Clinical validation of CT findings: not started here (see S25-T243 kit in the Sprint 25 report).

## Top risks
Taken from [risk-register.md](../risk-register.md).

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R22 | CT pipeline (GPU, registration error) slips v2.0 | 12 | Carried from S22; registration is on synthetic data only | Owner: medical-imaging-engineer |
| R44 | DICOM series reader blocked | 12 | Carried from S22; PR #246 (S21-T202) merged in Run 9 | Check the merged reader against the registration path. Owner: medical-imaging-engineer |
| R01 / R16 | CT content shown to users before CSO review | per register | Carried from S22 | Keep flags OFF until CSO sign-off. Owner: clinical-safety-officer |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 8 of 8 tracker rows merged | S22: 9 of 9 | n/a |
| Merged PRs, sprint-tagged | 8 (#283, #285, #286, #289, #292, #296, #302, #316) | S22: 9 | n/a |
| Registration error (TRE) on synthetic reference set | n/m (metric code merged in #286; no figure recorded here) | n/a | < 15 mm (plan) |
| Real CT run | n/m (no real data, no GPU run in this sprint) | n/a | n/a |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective. The retro is a human activity and did not happen.

## Learned
- Synthetic volumes prove the code path, not registration accuracy on real anatomy.
- Merging a feature with its flag OFF keeps the review gate in front of the user. Keep it that way until the CSO review is done.
