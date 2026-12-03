# Sprint 21 Report

Sprint dates: plan weeks 41-42 (`docs/plan/project-plan.en.md`, sprint table row S21: "Regulatory re-assessment for CT + safe DICOM intake", gate G0-R (CT)) | PRs checked 2026-12-04 with `gh pr list --state merged --search "merged:>=2026-12-03"` and `gh pr view` (Run 8, AI-run sprint) | Owner: PO/PM | Status: Draft (G0-R (CT) pack merged as #273, NOT READY; DICOM series reader #246 open and blocked)

## Goal
Re-assess regulation for CT features and build the safe intake path behind flags that are OFF by default: RDR-002 draft, ADR-0007 imaging storage, DICOM de-identification, DICOM and CT threat model, CT ZIP intake, CT upload API, CT hazard draft rows, CT licence register entries, and the CT test strategy. Met: partly. Ten of eleven tracker rows are merged. The DICOM series reader (T202) is still open and blocked after two review rounds. The G0-R (CT) gate pack (T210, #273) is merged and marked NOT READY. The CT feature cannot be used end to end, and no gate is signed.

## Delivered items (merged only)
| Task | Item | PR | Status |
| --- | --- | --- | --- |
| S21-T201 | RDR-002 draft for CT features (BR-042 confirmation for a human to sign) | #245 | merged |
| S21-T203 | DICOM de-identification per PS3.15 Basic profile, with burned-in text check | #266 | merged; completeness against the full PS3.15 table not verified (R43) |
| S21-T204 | ADR-0007 imaging storage (S3 plus Orthanc vs HealthImaging) | #244 | merged |
| S21-T205 | DICOM and CT threat model | #255 | merged |
| S21-T206a | Safe CT series ZIP extraction with bomb, traversal and symlink guards | #258 | merged |
| S21-T206b | CT series multipart upload API, up to 1 GB, flag OFF | #268 | merged (tracker row was changes-requested; GitHub shows merged 2026-12-03) |
| S21-T207 | CT datasets in the License Register and Dataset Card (no download) | #252 | merged |
| S21-T208 | CT hazard rows, draft-pending-CSO, in a separate file | #262 | merged; CSO review not done |
| S21-T209 | CT test strategy and synthetic DICOM edge-case set | #272 | merged |
| S21-T210 | G0-R (CT) evidence pack, NOT READY | #273 | merged; gate not signed |

## Not delivered / carried over
- S21-T202 DICOM series reading and slice-ordering spike: PR #246 is OPEN and blocked after two review rounds. Nothing in the CT intake path can read a series until it merges. S22 merged T212, T214, T215 and T217 on stubs and synthetic volumes, so the reader is still missing from the real CT path.
- S21-T210 G0-R (CT) evidence pack (NOT READY): PR #273 is merged. The pack is evidence only; the gate is not signed.
- Related open work: R8-F7 #280 (de-identification removes unknown tags and encrypted or original attribute sequences) is open, not merged. It may narrow part of R43 but does not replace a tag-by-tag check against the full PS3.15 table.
- The CT upload API (#268) has no reader behind it yet, so the flag must stay OFF.

## Human-only open items
- G0-R (CT) sign-off: human regulatory decision on RDR-002 and BR-042 confirmation. Not signed.
- CSO review of the CT hazard rows (HZ-025 to HZ-027 reserved). Rows stay draft until signed.
- DPO and security review of the CT de-identification scope and the ZIP intake limits before any real CT is accepted.
- Licence decision for TotalSegmentator weights (LIC-015 is UNVERIFIED). Not decided.
- Retro: not held. Demo recording: not made.

## Top risks
Taken from [risk-register.md](../risk-register.md) v0.6.

| ID | Risk | Score | Change | Action |
| --- | --- | --- | --- | --- |
| R17 | Feature drifts into medical-device scope (CT measurement) | 15 (red) | Status note: CT behind OFF flags, BR-042 wording in RDR-002 draft | Keep the flag OFF until G0-R (CT) is signed. Owner: regulatory-privacy-officer |
| R22 | CT pipeline slips v2.0 | 12 | Status note: series reader #246 blocked | Re-plan the series reader. Owner: medical-imaging-engineer |
| R43 | CT de-identification incomplete against full PS3.15 table | 15 (red) | New in v0.6 | Map every PS3.15 Basic tag, private tags and UIDs to a test. Owner: medical-imaging-engineer, security-engineer |
| R44 | DICOM series reader blocked | 12 | New in v0.6 | Fix #246 review findings or re-scope the spike. Owner: medical-imaging-engineer |
| R45 | TotalSegmentator weights licence (LIC-015) unverified | 12 | New in v0.6 | Verify licence before any run. Owner: regulatory-privacy-officer, data-curator |
| R01 | Users mistake illustrations for diagnosis | 15 (red) | Unchanged | No CT display before CSO review of HZ-025 to HZ-027. Owner: clinical-safety-officer |

## Metrics
Only measured values. "n/m" means not measured.

| Metric | This sprint | Previous | Target |
| --- | --- | --- | --- |
| Committed vs done (say/do) | 10 of 11 tracker rows merged (T202 open and blocked) | S20: 8 of 9 | n/a |
| Merged PRs, sprint-tagged | 10 (#244, #245, #252, #255, #258, #262, #266, #268, #272, #273) | S20: 8 | n/a |
| CT series read in CI | n/m (reader blocked) | n/a | 1 synthetic series (T202) |
| PS3.15 Basic tag coverage | n/m (no tag-by-tag report recorded) | n/a | 100% of Basic table (R43) |
| Cloud + LLM cost (USD) | n/a (no AWS apply, no LLM run) | n/a | n/a |

## Retro
Not held. AI-run sprint, no team retrospective. The retro is a human activity and did not happen.

Proposed carry-over actions for human review:

| Action | Owner | Due |
| --- | --- | --- |
| Decide: fix or re-scope #246 (second review round failed) | medical-imaging-engineer, PO | S22 planning |
| Record the G0-R (CT) decision on the merged pack (#273, NOT READY) | regulatory-privacy-officer | before any CT work |
| Run a PS3.15 tag-by-tag check against #266 | security-engineer | S22 |
| Verify LIC-015 weights licence | data-curator, regulatory-privacy-officer | S22 |

## Learned
- Flags OFF by default protect the product, but the flag is only a control if it is read at runtime. AppConfig reader is still not wired (R38), so the CT flags are OFF by code default, not by runtime control.
- Synthetic DICOM tests pass for the cases they cover. They do not prove coverage of the full de-identification table.
