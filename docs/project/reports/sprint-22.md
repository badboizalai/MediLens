# Sprint 22 Report

Sprint dates: plan weeks 43-44 (`docs/plan/project-plan.en.md`, sprint table row S22: "Slice viewer, segmentation, meshes from CT", gate G1-D round 2) | PRs checked 2026-12-04 with `gh pr list --state merged --search "merged:>=2026-12-03"` and `gh pr view` (Run 8, AI-run sprint) | Owner: PO/PM | Status: Draft (CT mesh quality tests #275 and CT mesh display #278 merged, display flag OFF; GPU run not done; no human gate signed)

## Goal
Build the CT path from slice viewer to mesh behind flags that are OFF by default: slice-viewer skeleton, TotalSegmentator step interface with a stub, scale-to-zero GPU module (design, no apply), label-to-region map, CT mask to GLB mesh on synthetic volumes, CT mesh display in the 3D viewer behind a flag, and the G1-D round-2 kit. Met: partly. All nine tracker rows are merged. The CT mesh display (T216, #278) is merged with its flag OFF, and mesh quality tests (T217, #275) are merged. No real TotalSegmentator run has happened, so the segmentation path is proven on a stub and on synthetic volumes only.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S22-T211 | Cornerstone3D slice-viewer skeleton, flag OFF | #264 | merged |
| S22-T212 | TotalSegmentator worker step: interface and stub (GPU run is a gap) | #265 | merged |
| S22-T213 | Scale-to-zero GPU worker Terraform module and serving design (no apply) | #257 | merged; not applied (see R28) |
| S22-T214 | TotalSegmentator label to region_code map and check | #256 | merged |
| S22-T215 | Marching cubes, decimation and GLB export on synthetic volumes | #271 | merged (tracker row was in-review; GitHub shows merged 2026-12-03) |
| S22-T218 | G1-D round-2 kit for training and model-use rights | #259 | merged; the gate itself is not signed |
| S22-T219 | Distillation plan with dataset versioning and lineage | #261 | merged |
| S22-T216 | CT mesh display in the 3D viewer behind a flag (flag OFF) | #278 | merged; not shown to users |
| S22-T217 | CT mesh quality and load budget tests on synthetic meshes | #275 | merged |

Outside the sprint tag: R8-F2 Unit selector (#279) is merged, so generic Unit viewers are reachable from the UI.

## Not delivered / carried over
- S22-T216 is merged with its flag OFF. No CT view is shown to users, and the flag stays OFF until the CSO review and the reader decision below.
- S22-T212 real TotalSegmentator run: not done. The worker step is a stub. Depends on LIC-015 (R45).
- DICOM series reader (S21-T202, PR #246) is still OPEN and blocked. The mesh path works only on synthetic volumes built in code, not on series read from DICOM. See R44.
- R8-F7 de-identification hardening (#280) is open, not merged.

## Human-only open items
- G1-D round-2 sign-off: NOT READY. Human data-curator and regulatory decision on training and model-use rights (LIC-015 UNVERIFIED).
- GPU run (D212) on real weights: not run. Needs the licence decision first.
- terraform apply of the GPU module: not run. CI and owner approval required (RULES C5).
- CSO review of CT mesh display before the flag is turned on or any CT view is shown to a user (R01, R16).
- Retro: not held. Demo recording: not made.

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.6.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R22 | CT pipeline (GPU, registration error) slips v2.0 | 12 | Status note: series reader blocked, GPU run not done | Re-plan at S23. Owner: medical-imaging-engineer |
| R28 | Terraform written but not applied | 12 | Status note: GPU module #257 merged as code only | Human-run plan review before any apply. Owner: cloud-devops-engineer |
| R44 | DICOM series reader blocked | 12 | New in v0.6 | Owner: medical-imaging-engineer |
| R45 | TotalSegmentator weights licence (LIC-015) unverified | 12 | New in v0.6 | Owner: regulatory-privacy-officer, data-curator |
| R46 | Hidden-text routing raises OCR cost | 9 | New in v0.6 | Owner: ai-ml-engineer, mlops-engineer |
| R38 | AppConfig reader not wired | 12 | Status note: CT flags rely on code defaults | Wire the reader before any flag change. Owner: cloud-devops-engineer, backend-engineer |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 9 of 9 tracker rows merged (T216 flag OFF) | S21: 10 of 11 | n/a |
| Merged PRs, sprint-tagged | 9 (#256, #257, #259, #261, #264, #265, #271, #275, #278) | S21: 10 | n/a |
| Mesh size and triangle budget (synthetic) | n/m (T217 tests merged in #275; no figure recorded in this report) | n/a | size budget per medilens-3d-medical-artist |
| Real segmentation run | n/m (no GPU run) | n/a | n/a |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective. The retro is a human activity and did not happen.

Proposed carry-over actions for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Decide G1-D round 2 outcome for LIC-015 | data-curator, regulatory-privacy-officer | before any GPU run |
| Decide the series reader path (#246 fix or re-scope) before the CT mesh flag is turned on | medical-imaging-engineer, PO | S23 planning |
| Review and merge or close #280 (R8-F7 de-identification hardening) | security-engineer, PO | S23 planning |

## Learned
- A stub step and synthetic volumes show that the code path works. They do not show that segmentation of real CT is accurate. Every CT figure stays labelled synthetic.
- Keep GPU and infra modules as code only until the licence and the plan review are done.
