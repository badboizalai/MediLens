# CT test strategy (v2 CT features) — S21-T209

Owner: QA. Reviewers: imaging, security. Extends `docs/qa/test-strategy.md`; rules from RULES C4. Status: draft, 2026-12-03.
All CT features ship behind flags (default off). Data is synthetic only (RULES A5, C4).

## 1. Scope

| Component | Where | State on main |
| --- | --- | --- |
| Safe ZIP intake | `apps/worker/src/medilens_worker/intake/ct_zip.py` | merged (S21-T206a) |
| De-identification (PS3.15 Basic) | `apps/worker/src/medilens_worker/imaging/deid.py` | merged |
| Segmentation step + stub | `apps/worker/src/medilens_worker/imaging/segment.py` | merged (S22-T212) |
| CT upload API | `apps/api` | PR #268 open: add tests when merged |
| Slice viewer skeleton | `apps/web/src/**/ct-viewer` (`CtSliceViewer`, `flag.ts`, `synthetic.ts`) | merged, synthetic volume only |
| DICOM series reader / slice ordering | S21-T202 (PR #246) | blocked: ordering cases are `skip`ped with this reason |
| Mesh (marching cubes to GLB) | S22-T215 (PR #271) | open: add tests when merged |

Out of scope here: v1 flows (see `test-plan-v1.md`), real-data accuracy of segmentation (see section 7).

## 2. Test levels (RULES C4)

| Level | CT content | Where |
| --- | --- | --- |
| Unit | de-id table, region map, ZIP guards, reason codes | `apps/worker/tests/{intake,imaging}`, `tests/imaging` |
| Integration (in-process) | synthetic series -> ZIP -> `extract_ct_zip` -> `deidentify` -> byte-level identifier scan | `tests/ct/` (this task) |
| Integration (Testcontainers) | CT upload API with Postgres RLS, authz template per endpoint | `apps/api/tests` (after PR #268) |
| Contract/API | CT presign/complete schemas, Problem Details, flag-off 404/403 | schemathesis in `apps/api` |
| E2E (Playwright, critical only) | flag on: upload -> viewer shows "illustration" banner; flag off: no CT entry | `tests/e2e` (later; needs web+api) |
| Load (k6) | CT upload of large ZIP, viewer load | `tests/load`, before gates |

Determinism: no network, injected clock, fresh `uuid`s via `generate_uid()` are the only randomness and never asserted on.

## 3. Synthetic data

`tests/ct/synthetic_ct.py` builds series in code (pydicom, a worker dependency): `Nguyen Van Test`, `19000101`, `FAKE-*` ids, 2x2 pixels. No DICOM file is committed. Edge cases: shuffled order, reversed normal, duplicate slice, missing slice, mixed series, non-CT modality, BurnedInAnnotation YES/missing, private tag, nested-sequence identifier, huge frame/dimension header with 4 bytes of data, malicious ZIPs (traversal, absolute, backslash, nested archive, bomb).

## 4. Threat-model and hazard mapping

| Threat (`threat-model-ct.md`) | Test |
| --- | --- |
| C-10 bomb, C-11 nested, C-12 traversal | `test_malicious_layouts_*`, `test_zip_bomb_rejected` (+ `test_ct_zip.py`: symlink, encrypted, size mismatch) |
| C-13 huge count/frame | `test_huge_header_does_not_inflate` (entry/ratio caps in `test_ct_zip.py`) |
| C-16 PHI in logs/errors | assert errors carry reason code only (`DeidRejected`, `CtZipRejected`) |
| C-20, C-21 header and private tags | `test_deid_leaves_no_identifier_bytes`, `test_odd_series_*` (nested sequence, private block) |
| C-22 UIDs | `test_deid.py` remap tests |
| C-23 burned-in | `test_burned_in_yes_rejected`, `test_burned_in_missing_not_passed`, strict-default review test |
| C-25 de-id skipped | every ingest test runs de-id; flag-off refusal test |
| C-01 (API), C-61 (workers) flag-off bypass | `test_flag_off_refused` (worker, C-61); API flag-off 404 test after PR #268 (C-01) |
| C-51 GLB metadata carries no identifiers/UIDs | once PR #271 lands: build GLB from a synthetic series carrying fake UIDs/tag values; assert mesh names are `region_code` only, no `extras`, fixed generator, no UID/file name/tag value in the bytes |
| C-50, C-24 no skin/face surface exported | once PR #271 lands: assert exported mesh names are only allowlisted internal-organ `region_code`s; synthetic head-bearing volume yields no skin/body-outline mesh (head CT stays out of v2 until CT-O01) |

| Hazard (`safety/hazard-log-ct-draft.csv`) | Check |
| --- | --- |
| HZ-028 read as diagnosis | UI copy test: illustration banner present, no diagnostic words (web) |
| HZ-029 wrong organ / resected | segmentation region-map tests (`tests/imaging`); golden cases need real data (section 7) |
| HZ-030 implied measurement | BR-042 checks below |
| HZ-031 L/R flip | reversed-normal case, pending S21-T202 |
| HZ-032 wrong series/patient | mixed-series and non-CT cases, pending S21-T202 (ZIP keeps both series today) |
| HZ-033 burned-in/residual identity | burned-in and byte-scan tests; pixel OCR is a stub (`OCR_NOT_CHECKED` held for review) |
| HZ-034 stale study date | mesh/cache key includes study id (S22-T215) |
| HZ-035 window presets imply finding | web test: preset labels are anatomical (bone, soft tissue, lung), never diseases |
| HZ-036 stub shown as real | `test_segment.py`: stub output refused unless `allow_stub` |
| HZ-037 stale view on slow load | web test: loading state clears previous study |

## 5. BR-042 checks (illustrate only, no measurement)

- Grep gate in CI over CT UI/API/worker for measurement vocabulary (`mm`, `cm`, `volume`, `diameter`, `HU` readouts, scale bars, ruler/measure tools) with an allow-list for non-user-facing code; fails on new hits.
- Viewer test: no pixel spacing, slice thickness, HU or coordinate is rendered; no measuring interaction exists.
- API schema test: CT responses expose no size/volume/spacing fields.
- Copy review (QC) of CT strings for "diagnosis/dose/prognosis" words (VI and EN).

## 6. Performance budgets (targets, to be confirmed with imaging/SRE)

| Item | Budget |
| --- | --- |
| Extract + de-id, 500 slices x 0.5 MiB | < 60 s on a worker, peak RSS < 1 GiB (stream, never load the ZIP) |
| ZIP guard rejection (bomb/traversal) | < 1 s, dest left empty |
| Viewer first slice | < 2 s on broadband; scroll >= 30 fps |
| Mesh GLB (S22-T215) | within the v1 GLB size budget; load < 5 s |
| CT upload API p95 (presign/complete) | < 300 ms |

## 7. Gaps: real data or GPU required

- Segmentation accuracy, mislabel and resection behaviour: needs a licensed dataset (gate G1-D) and a GPU (TotalSegmentator). Not testable with synthetic data.
- Pixel burned-in OCR recall: needs real-looking burned-in text images; today a stub.
- Vendor private-tag variety and codec parser bugs (JPEG 2000, JPEG-LS, RLE): needs a fuzz corpus; consider a pydicom fuzz job on generated malformed headers.
- Real orientation conventions (gantry tilt, prone, non-axial): synthetic only covers a simple flip.
- Malware scanning: scanner is a stub (`noop_scan`); test with EICAR once GuardDuty/ClamAV is wired.

## 8. Entry / exit criteria

Entry: feature merged behind its flag; synthetic builder covers its inputs; owner named.
Exit for enabling CT for beta users: all of section 4 green or explicitly waived by security/CSO; no skipped test without task id; strict de-id (OCR wired) so no `OCR_NOT_CHECKED` holds; BR-042 gate green; CT hazards HZ-028..037 each have a passing test or an accepted residual in the Clinical Safety Case; 0 open Sev1/Sev2 CT defects.

## 9. Flag-off tests

Every CT entry point refuses with a stable code when its flag is off: worker (`ct_disabled`, `CT_DISABLED`, `CtDisabledError`) in this repo; API route returns the same as an unknown route; web `ct-viewer` page renders nothing and no CT nav entry. Run the whole CT suite once with flags off as a smoke job to prove nothing leaks into v1 flows.

## 10. Mesh quality and load budget (S22-T217)

`tests/ct-mesh/` runs `mask_to_glb` on synthetic volumes (sphere, torus, two blobs, thin tube, multi-region with a many-labels spine region): 3D-artist budget script, triangles and size budgets, watertight edges, outward winding (signed volume computed in the test only, BR-042), degenerate triangles, bbox centring, region_code-only names (C-50/C-51), and a 128^3 smoke time bound. The "< 5 s on 4G" load budget is computed from GLB size over a named assumed throughput constant (an assumption, not a browser run). Run: `uv run pytest tests/ct-mesh -q`.

## 11. GPU pipeline load (S25-T244)

`tests/load/gpu-pipeline/` models queue -> segmentation worker -> mesh (cold start, queue depth, p50/p95, SLO pass/fail) against a local stub; staging steps are in its README. SLO numbers there are assumptions pending SRE/mlops confirmation.
