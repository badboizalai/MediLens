# Gate G0-R (CT) - Regulatory re-run before CT features: evidence pack

> Draft prepared by AI (owner skill: medilens-qc-release-gatekeeper; reviewers: regulatory-privacy-officer, clinical-safety-officer). **Educational, not legal advice. AI does not sign gates** (RULES A3, [README](README.md)). Version 0.2, 2026-12-04. Task S21-T210. This pack collects evidence for the human approvers. It is not a regulatory decision.

**Criterion (plan workbook, sheet Gates, row G0-R (CT), S21):** "RDR-002 approved; BR-042 confirmed (illustrative anatomy only); expert opinion if needed". **Approver:** REG + CSO (humans). The closed v1 pack [G0-R.md](G0-R.md) section 3 asked for this re-run.

## Decision

**NOT READY. AI prepares evidence only; REG/legal and the CSO sign this gate.**

[RDR-002](../../regulatory/RDR-002.md) is an unsigned draft. Its own proposal is "Undetermined - seek advice", and no expert opinion is on file. Every CT hazard row is `draft-pending-CSO`. The engineering pieces are merged with all CT paths off by default, but merged code does not show regulatory approval. No CT feature may reach real users or real DICOM until section 4 is signed.

Status vocabulary for this pack: `PASS` (evidence on `main` does what the row claims, no human approval implied), `OPEN` (evidence exists but is a draft, unverified or in an open PR), `NOT STARTED` (no evidence), `HUMAN` (only a named person can close it). In the [README](README.md) vocabulary, `PASS` = met for the engineering claim only, `OPEN` = partially met, `NOT STARTED` and `HUMAN` = not met.

## 1. Evidence
| # | Item | Evidence | Status | Owner | What is missing |
| --- | --- | --- | --- | --- | --- |
| 1 | Regulatory Decision Record for CT | [regulatory/RDR-002.md](../../regulatory/RDR-002.md) (#245) | HUMAN | human REG / legal counsel | Unsigned draft. Its proposal is "Undetermined - seek advice". `VERIFY:` and `EXPERT:` items are open, and the CT paragraph in [intended-use.md](../../regulatory/intended-use.md) is not written yet |
| 2 | Imaging storage decision | [ADR-0007](../architecture/adr/0007-imaging-storage.md) (#244), status Proposed | OPEN | solution-architect, accepted by a human | ADR is not accepted. Threat model and GPU design depend on it |
| 3 | CT threat model | [threat-model-ct.md](../security/threat-model-ct.md) (#255) | OPEN | security-engineer | Must be reviewed again once ADR-0007 is accepted and a real CT store or GPU provider is chosen |
| 4 | CT hazard log | [hazard-log-ct-draft.csv](../../safety/hazard-log-ct-draft.csv) and [notes](../../safety/hazard-log-ct-draft-notes.md) (#262): HZ-028..HZ-037, 10 rows, all `draft-pending-CSO` | HUMAN | clinical-safety-officer (human) | CSO review and acceptance of each row and its controls. The rows are not merged into `hazard-log.csv` yet |
| 5 | CT dataset licences | [license-register.csv](../../data/license-register.csv) LIC-014..LIC-017 (#252) | OPEN | data-curator + REG co-sign | Licence terms marked `VERIFY` / `unclear` (IDC collection, TotalSegmentator weights per task, TCIA per collection, MSD). LIC-018 (synthetic DICOM, own) is `approved` but has no REG co-sign |
| 6 | CT dataset card | [ml/datasets/synth/CT_DATASET_CARD.md](../../ml/datasets/synth/CT_DATASET_CARD.md) (#252) | PASS | data-curator | Synthetic only. Does not cover any real or public CT data, which needs G1-D first |
| 7 | DICOM de-identification | [deid.py](../../apps/worker/src/medilens_worker/imaging/deid.py) (#266): PS3.15 Basic profile, fails closed (unlisted attributes removed, rejects when CT is disabled) | PASS | medical-imaging-engineer | Burned-in pixel text and real-vendor private tags are tested on synthetic data only. Needs QA on real data under a DUA after the gate |
| 8 | Safe CT ZIP intake | [intake/ct_zip.py](../../apps/worker/src/medilens_worker/intake/ct_zip.py) (#258): size, entry-count, ratio and traversal guards | PASS | medical-imaging-engineer | None for this gate |
| 9 | Segmentation step | [segment.py](../../apps/worker/src/medilens_worker/imaging/segment.py) (#265): off unless `WORKER_CT_ENABLED=true`; stub output refused unless `allow_stub` (HZ-036) | PASS | medical-imaging-engineer | Real TotalSegmentator use depends on LIC-015 (row 5) |
| 10 | CT upload API | [document router](../../apps/api/src/medilens/modules/document/api/router.py) (#268, merged): CT routes answer 404 unless `ct_enabled` (default `False`); authz tests in `test_ct_upload.py` and the route matrix | PASS | backend-engineer | Merged code is not approval of this gate. S3 multipart is tested against fakes only |
| 11 | Slice viewer skeleton | [ct-viewer](../../apps/web/src/features/ct-viewer/) (#264): route returns 404 unless `NEXT_PUBLIC_CT_VIEWER_ENABLED=true`; synthetic stack only; disclaimer rendered in every state | PASS | frontend-engineer | Cornerstone adapter not built. Disclaimer wording needs REG/CSO review (row 1, row 4) |
| 12 | GPU worker module | [infra/terraform/modules/gpu-worker](../../infra/terraform/modules/gpu-worker/) (#257): `enabled = false` by default, not wired into any env, never applied | PASS | cloud-devops-engineer | Nothing deployed (by design) |
| 13 | G1-D round 2 (rights to train and ship) | [data/G1-D-r2.md](../../data/G1-D-r2.md) (#259): NOT READY | HUMAN | data-curator + REG | Only the synthetic source passes. Public CT sources are UNVERIFIED |
| 14 | DPIA / OTIA covering CT | [DPIA-v1.md](../../regulatory/privacy/DPIA-v1.md), [OTIA.md](../../regulatory/privacy/OTIA.md) | NOT STARTED | human DPO / REG | Neither covers DICOM, imaging storage or GPU processing yet |
| 15 | Expert opinion (if REG needs it) | None | NOT STARTED | human REG | RDR-002 records that no expert opinion has been obtained |
| 16 | Series reader / slice ordering | PR #246 (S21-T202), open, **blocked** after two failed review rounds (RULES B4) | HUMAN | owner (PM) decides | Owner picks: allow review round 3, or merge with the corrupt-file error handling as a follow-up |
| 17 | Claims lint on this pack | `claims_lint.py docs/gates/G0-R-CT.md` | PASS | regulatory-privacy-officer | Covers this file only |
| 18 | Mask to mesh (GLB) | [imaging/mesh.py](../../apps/worker/src/medilens_worker/imaging/mesh.py) (#271, merged, S22-T215) | PASS | medical-imaging-engineer | Synthetic volumes only. Mesh-as-illustration labelling is checklist B5 |
| 19 | CT test strategy | [ct-test-strategy.md](../qa/ct-test-strategy.md) and [tests/ct](../../tests/ct/) (#272, merged, S21-T209) | PASS | qa-engineer | The edge-case set is synthetic only |
| 20 | Mesh quality and load budget tests | `tests/ct-mesh/` (PR #275, S22-T217, merged): budgets, winding, C-51/C-50 checks on synthetic volumes | PASS | qa-engineer | Engineering evidence only; no real CT, no browser load test |

Counts: PASS 11 (6-12, 17-20), OPEN 3 (2, 3, 5), NOT STARTED 2 (14, 15), HUMAN 4 (1, 4, 13, 16).

## 2. BR-042 confirmation checklist (illustrative anatomy only)
AI can show what the code and documents do. Only REG and the CSO can confirm BR-042 for CT.

| # | Check | Evidence | AI view | Human confirms |
| --- | --- | --- | --- | --- |
| B1 | No automated finding detection: findings come only from the existing radiology report text | [RDR-002](../../regulatory/RDR-002.md) feature row and decision question 2; [segment.py](../../apps/worker/src/medilens_worker/imaging/segment.py) outputs organ labels for meshes only | consistent | REG, CSO |
| B2 | No measurement shown to users (no lesion size, volume or density from voxels) | No measurement tool in [ct-viewer](../../apps/web/src/features/ct-viewer/); hazard rows [HZ-028..037](../../safety/hazard-log-ct-draft.csv) | consistent | CSO |
| B3 | No diagnosis, dosing or prognosis in CT text | [forbidden-claims.md](../../regulatory/forbidden-claims.md); claims lint (row 17) | consistent | REG <!-- claims-ok: boundary statement --> |
| B4 | Disclaimer visible in the viewer | `CtSliceViewer.tsx` renders `t('disclaimer')` in loading, error, empty and loaded states; tested in `CtSliceViewer.test.tsx` (#264) | present | REG approves wording |
| B5 | Segmentation mesh is labelled as an illustration, not a reading of the scan | RDR-002 intended-use section (`VERIFY:`); HZ rows | draft only | REG, CSO |
| B6 | All CT paths off by default | `WORKER_CT_ENABLED` (worker, deid + segment), `NEXT_PUBLIC_CT_VIEWER_ENABLED` (web), gpu-worker `enabled = false`; API `ct_enabled = False` (#268) | off | QC rechecks at release |
| B7 | Stub segmentation never reaches users | `StubOutputRefusedError` in [segment.py](../../apps/worker/src/medilens_worker/imaging/segment.py) (HZ-036) | enforced | CSO |
| B8 | No real DICOM in repo or dev/staging | Synthetic only ([CT_DATASET_CARD.md](../../ml/datasets/synth/CT_DATASET_CARD.md), LIC-018); `imaging/dicom-real` gitignored | consistent | REG / DPO |

## 3. Human actions before GO (exact list)
1. **REG / legal counsel:** resolve every `VERIFY:` and `EXPERT:` item in RDR-002, write the CT paragraph in `intended-use.md`, and sign RDR-002 with a decision.
2. **REG:** decide whether an external expert opinion on medical-device classification is needed (Decree 98/2021 as amended, Circular 05/2022). If yes, obtain it and link it in RDR-002.
3. **CSO:** review HZ-028..HZ-037, accept or change each control, then merge the accepted rows into `safety/hazard-log.csv`.
4. **DPO / REG:** update the DPIA and OTIA for CT (DICOM, imaging storage, GPU processing, region).
5. **Architecture owner (human):** accept or change ADR-0007. The security engineer then re-checks the CT threat model.
6. **PM (owner):** decide on the blocked series reader PR #246 (allow round 3, or merge with a follow-up task).
7. **Note:** CT upload (#268), mesh (#271), CT test strategy (#272) and mesh quality tests (#275) are merged; merging is not approval of this gate.
8. **REG + data-curator:** verify LIC-014..LIC-017 (incl. LIC-015 TotalSegmentator weights: commercial and product use of the model) and co-sign LIC-018 (also needed for G1-D round 2).
9. **REG + CSO:** confirm or reject checklist B1-B8 and sign section 4.
10. **Cloud/DevOps (owner deploy, before `ct_enabled` is turned on):** grant the API task role `s3:ListBucketMultipartUploads`, `s3:ListMultipartUploadParts` and `s3:AbortMultipartUpload` on the quarantine bucket (recorded in #268).

## 4. Sign-off (humans only)
| Role | Name | Decision (GO / NO-GO / GO with conditions) | Conditions | Signature | Date |
| --- | --- | --- | --- | --- | --- |
| REG (regulatory-privacy-officer, human) / legal counsel | | | | | |
| CSO (clinical-safety-officer, human) | | | | | |
| QC (evidence check) | | | | | |

## 5. Version history
| Version | Date | Author | Note |
| --- | --- | --- | --- |
| 0.1 | 2026-12-03 | AI (qc-release-gatekeeper), S21-T210 | Initial pack; NOT READY; unsigned |
| 0.2 | 2026-12-04 | AI (qc-release-gatekeeper), S21-T210 | Rows 10, 18, 19 cite merged #268, #271, #272; row 20 added for #275 (open); #246 still blocked; NOT READY; unsigned |
