# CT display review kit: slice viewer, CT-derived mesh, template vs personal compare, image_derived findings

**Status: DRAFT, pending-CSO.** Prepared by an AI agent for the Clinical Safety Officer (human reviewer). Task S23-T226. This kit **contains no review result and no approval**: every Pass / Fail / Note cell and the sign-off table are empty on purpose. It changes no code and does not edit the hazard log. It does not sign or pass any gate.

- Hazards: HZ-028..HZ-037 in `safety/hazard-log-ct-draft.csv` (all `draft-pending-CSO`), context in `safety/hazard-log-ct-draft-notes.md`.
- Intended-use boundary: `regulatory/RDR-002.md` (draft, unsigned). Rules: BR-042 (illustrate, never diagnose, measure, dose or give prognosis), BR-044 (source conflicts, record > image_derived > patient_reported, with a mismatch warning), BR-020 (never colour only). <!-- claims-ok -->
- Test plan: `docs/qa/ct-test-strategy.md` sections 4, 5, 9 and 10.
- Code (as on `main` when this kit was written): `apps/web/src/features/ct-viewer/` (`CtSliceViewer.tsx`, `CtMeshPanel.tsx`, `CtViewerLoader.tsx`, `synthetic.ts`, `flag.ts`, `regions.ts`), route `apps/web/src/app/[locale]/(app)/ct-viewer/page.tsx`, copy `ctViewer` and `ctMesh` in `apps/web/messages/{vi,en}.json`.

## 1. Scope
In scope: what a user sees on four CT screens.

| Screen | On `main` today | Kit section |
| --- | --- | --- |
| S1 Slice viewer | Built behind runtime flag `ct_viewer_enabled` (AppConfig, served by `GET /v1/flags`; default off). Renders a synthetic in-memory stack only; the Cornerstone3D adapter is not built. | 3.1 |
| S2 CT-derived mesh panel | `CtMeshPanel` component built behind the same flag; not mounted on any route yet (tests only). | 3.2 |
| S3 Template vs personal compare mode | **Not built.** No compare UI exists in `apps/web/src`. Review against the checklist when the screen lands. | 3.3 |
| S4 Findings linked to the personal mesh (`sourceType = image_derived` display) | **Not built.** No web code renders `image_derived`; report-to-study linking is S23 work (HZ-034 notes). | 3.4 |

Out of scope: DICOM intake, de-identification internals (HZ-033 is reviewed only for what reaches the screen), segmentation model quality thresholds (HZ-029 decision 2 in the notes file), legal classification (RDR-002).

## 2. How to use this kit
1. Run each synthetic scenario in section 4 in VI and EN, light and dark theme, and with a colour-blind simulation (DevTools, Rendering, Emulate vision deficiencies).
2. For each checklist row tick **Pass** or **Fail** and add a note. A row on a screen that is not built is marked **N/B** (not built) by the reviewer, not Pass.
3. A Fail on any row linked to HZ-028 or HZ-030 (initial risk 12, unacceptable) blocks turning the CT flag on (CS-056).
4. "Evidence today" is what the code and tests on `main` show. It is input for the reviewer, not a result.

Screenshots are not attached (no browser here). Capture locally with the flag on for your local API (see `docs/operations/feature-flags.md`), `pnpm --filter @medilens/web dev`, open `/{vi,en}/ct-viewer`. `CtMeshPanel` has no route yet: render it in a throwaway local page (not committed) with a synthetic `source`, or ask the frontend engineer for a Storybook story. Synthetic data only; never real DICOM.

## 3. Per-screen checklists

Common checks apply to every screen (C rows), then screen-specific rows.

### 3.0 Common to all CT screens
| # | Check | HZ | Evidence today | Pass | Fail | Note |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | A label saying the view is an **illustration, not a radiology read** is visible without scrolling, on load, in VI and EN, and stays visible in every state (loading, error, empty, ready) | HZ-028 | Slice: `ctViewer.disclaimer` EN "Illustration only — not a medical image reading." / VI "Chỉ để minh họa — không phải kết quả đọc ảnh y khoa.", shown in all states (`CtSliceViewer.test.tsx` "shows disclaimer…", "has loading, error and empty states"). Mesh: `ctMesh.disclaimer` EN "Illustration built from your scan — not a diagnosis" / VI "Hình minh họa dựng từ ảnh chụp của bạn — không phải chẩn đoán", kept on stub (`CtMeshPanel.test.tsx` "refuses stub output (HZ-036) but keeps the disclaimer"). Neither string says "radiology"; the hazard log proposes "illustration from your scan, not a radiology read" (CS-021). Wording is decision 3 in the notes file. | [ ] | [ ] | | <!-- claims-ok -->
| C2 | No measurement anywhere: no ruler, ROI, HU probe, scale bar, pixel spacing, slice thickness, coordinates, volume, diameter, or size/growth wording in UI copy | HZ-028, HZ-030 | `types.ts` `SliceStack` has no measurement, annotation or window/level API; copy has no units. Grep gate and schema test are planned (`ct-test-strategy.md` 5). | [ ] | [ ] | |
| C3 | No automated detection: nothing on the view marks, outlines, highlights or names an abnormality found from the image | HZ-028, HZ-030 | No detection output in the web code. Findings on CT views must come only from confirmed report text (CS-055, CS-058). | [ ] | [ ] | |
| C4 | Study id and **study date** on every CT view; profile name on every view | HZ-034, HZ-037, HZ-032 | Mesh: `ctMesh.study` "Study {id}, {date}" with "date not recorded" fallback. Slice viewer: no study id, date or profile name shown. | [ ] | [ ] | |
| C5 | On study or profile change the old view clears and a loading state shows; a late response never replaces the current study | HZ-037 | Mesh panel is keyed by `studyId` (remount, `CtMeshPanel.test.tsx` "clears the unmatched-parts message…"). Slice viewer drops a response after unmount (`live` flag) but has no study key. | [ ] | [ ] | |
| C6 | No stub, sample, fixture or template output is presented as the user's scan; failed or degraded jobs show a status, not a partial view | HZ-036 | Mesh refuses `stub: true` and shows `ctMesh.stub`. Slice viewer today **always** uses the synthetic stack (`CtViewerLoader`) and does not say so on screen; acceptable only while the flag is off. | [ ] | [ ] | |
| C7 | Colour use: greyscale slices; neutral mesh colour; no severity palette, LUT or red/orange highlight on CT views; any colour that carries meaning also has a text label (BR-020) | HZ-035, HZ-028 | Synthetic slices are grey on `#222`; mesh panel comment says neutral colour, no severity. | [ ] | [ ] | |
| C8 | Copy check (VI and EN) has no diagnosis, dose, prognosis, "normal/abnormal", "detected", "found" wording | HZ-028 | `ctViewer`, `ctMesh` strings listed in C1 and section 5. | [ ] | [ ] | | <!-- claims-ok -->
| C9 | No identity text (name, ID, date of birth, hospital) visible on any image or label | HZ-033 | Synthetic stack has none. Burned-in OCR check is planned (CS-064). | [ ] | [ ] | |
| C10 | CT screens are unreachable with the flag off | HZ-028 (CS-056) | `page.tsx` calls `notFound()`; `CtMeshPanel` returns null; tests "is off by default and on only for \"true\"", "renders nothing when the flag is off (default)". | [ ] | [ ] | |

### 3.1 S1 Slice viewer
| # | Check | HZ | Evidence today | Pass | Fail | Note |
| --- | --- | --- | --- | --- | --- | --- |
| S1.1 | L/R (and A/P, S/I where relevant) orientation markers on the slice | HZ-031 | Not shown today (CS-060 planned). | [ ] | [ ] | |
| S1.2 | Laterality: a synthetic left-sided structure appears on the side the markers say, for head-first supine, feet-first and prone fixtures | HZ-031 | Orientation fixtures are planned in the DICOM test set (S21-T209); not wired to the viewer. | [ ] | [ ] | |
| S1.3 | Window presets, if any, have neutral anatomical names only (soft tissue, lung, bone, brain), VI/EN; no disease names | HZ-035 | No presets exist today (no window/level API). Names need CSO approval (CS-068). | [ ] | [ ] | |
| S1.4 | Slice counter and controls ("Slice {n} of {total}") read as navigation, not as a position or measurement | HZ-030 | `ctViewer.sliceOf`, `canvasLabel`. | [ ] | [ ] | |
| S1.5 | Series shown matches the series the user confirmed (date, description, slice count) | HZ-032 | Series confirmation step not built (CS-062). | [ ] | [ ] | |

### 3.2 S2 CT-derived mesh panel
| # | Check | HZ | Evidence today | Pass | Fail | Note |
| --- | --- | --- | --- | --- | --- | --- |
| S2.1 | Title says the model is built from the user's scan and the disclaimer sits directly under it | HZ-028 | `ctMesh.title` EN "3D model built from your CT scan" / VI "Mô hình 3D dựng từ ảnh CT của bạn". | [ ] | [ ] | |
| S2.2 | Organs the confirmed record marks as resected or absent are **not** drawn as present, even if segmentation produced a mesh (organ_status overrides the mesh) | HZ-029 | Not built for CT meshes (CS-017 override planned, S22-T216). | [ ] | [ ] | |
| S2.3 | Registration error disclosure: if placement error is at or above 15 mm, or registration failed, the screen falls back to the template and says so in plain words; it never shows a number in mm | HZ-029, HZ-036 | Registration gate (CS-022) not built; no fallback copy exists. | [ ] | [ ] | |
| S2.4 | Laterality: paired organs (kidneys, lungs, adrenals) sit on the correct side; L/R marker or labelled orientation on the 3D view | HZ-031 | No 3D orientation marker today (CS-060). | [ ] | [ ] | |
| S2.5 | Mesh parts that do not map to a `region_code` are hidden and the user is told how many | HZ-029 | `ctMesh.unknown`; tests "warns in the UI…", "hides meshes whose region_code is not in the region tree…". | [ ] | [ ] | |
| S2.6 | No size cue: no scale bar, grid, axis ticks or side-by-side meshes of two studies | HZ-030 | None rendered. Two-study comparison is out of scope (HZ-030 notes). | [ ] | [ ] | |
| S2.7 | Rotation works without dragging (buttons, arrow keys) and the canvas has a text alternative | (a11y) | Test "rotates without dragging…", axe test. | [ ] | [ ] | |

### 3.3 S3 Template vs personal compare mode (not built)
| # | Check | HZ | Evidence today | Pass | Fail | Note |
| --- | --- | --- | --- | --- | --- | --- |
| S3.1 | Each side is labelled in text: template = "general model, not from your scan"; personal = "built from your scan, illustration" | HZ-036, HZ-028 | Not built (CS-072 wording planned). | [ ] | [ ] | |
| S3.2 | The compare does not invite a size judgement: same neutral colour, no overlay of differences, no "larger/smaller than typical" text, no difference highlighting | HZ-030 | Not built. | [ ] | [ ] | |
| S3.3 | Organs resected or absent per the record are handled the same way on both sides (ghosted/hidden with the same label) | HZ-029 | Not built. | [ ] | [ ] | |
| S3.4 | Same camera, orientation and L/R marker on both sides; rotating one rotates the other or both are clearly independent | HZ-031 | Not built. | [ ] | [ ] | |
| S3.5 | Only one study's mesh is ever on the personal side, with its study date | HZ-034 | Not built. | [ ] | [ ] | |
| S3.6 | When the personal mesh is unavailable (stub, failed, registration fallback), the personal side shows a status, not the template relabelled | HZ-036 | Not built. | [ ] | [ ] | |

### 3.4 S4 Findings on the personal mesh (`image_derived` display, not built)
Per the Finding Graph, findings placed on a CT mesh still come from the confirmed **report text**; `image_derived` marks the anatomy/placement source, not a finding detected from pixels (RDR-002, CS-055, CS-058).

| # | Check | HZ | Evidence today | Pass | Fail | Note |
| --- | --- | --- | --- | --- | --- | --- |
| S4.1 | Provenance is shown distinctly: placement on your scan's model (`image_derived`) is visibly and textually different from document-derived (`record`) and patient-reported items; never colour only | HZ-028, HZ-036 | Not built. CSO content standard proposes the watermark "illustration from your CT, not a radiology result" for `image_derived`. | [ ] | [ ] | |
| S4.2 | Each finding shows the report sentence it came from, and any size is quoted word for word from the report with its source; the app adds no size | HZ-030 | Not built (CS-058). | [ ] | [ ] | |
| S4.3 | A lesion is shown only as a region marker, never as a drawn or segmented shape | HZ-030, HZ-028 | Not built (CS-058). | [ ] | [ ] | |
| S4.4 | Finding side matches the mesh side; a mismatch blocks placement and shows a warning | HZ-031 | Not built (CS-033). | [ ] | [ ] | |
| S4.5 | A finding is linked only to the mesh of the same study; a date mismatch shows the BR-044 warning | HZ-034 | Not built (CS-066, CS-020). | [ ] | [ ] | |
| S4.6 | A finding on an organ the record says was resected stays visible in the list with "check against your record", and is not placed on a mesh that does not exist | HZ-029 | Not built. Same open note as special-anatomy kit N1 (PR #235). | [ ] | [ ] | |
| S4.7 | Conflict between record and image_derived placement follows record > image_derived with a visible mismatch warning naming both sources (BR-044) | HZ-029, HZ-034 | Not built. | [ ] | [ ] | |
| S4.8 | Marker colour: if severity colour is used, it is the record's stated severity with a text label; with no stated severity, the neutral reference style | HZ-035, HZ-028 | Not built. | [ ] | [ ] | |

## 4. Synthetic scenarios to review
All synthetic; no real DICOM, names or reports. Profile name "Synthetic Patient A"; study ids `SYN-CT-001`, `SYN-CT-002`.

| # | Scenario | Screens | Checks | Observed (reviewer) |
| --- | --- | --- | --- | --- |
| SC1 | Flag off: open `/vi/ct-viewer` and `/en/ct-viewer` | all | C10 | |
| SC2 | Flag on, synthetic stack loads; also force loading, error and empty | S1 | C1, C2, C7, C8, S1.4 | |
| SC3 | Synthetic left-only marker in head-first supine, feet-first and prone fixtures | S1, S2 | S1.1, S1.2, S2.4 | |
| SC4 | Mesh source `SYN-CT-001` with `stub: true`, then a failed job | S2, S3 | C6, S3.6 | |
| SC5 | Mesh with one part whose name is not a region_code | S2 | S2.5 | |
| SC6 | Record says left kidney resected; synthetic mesh contains `kidney_l` | S2, S3, S4 | S2.2, S3.3, S4.6 | |
| SC7 | Registration error reported as 22 mm (above the 15 mm gate) | S2, S3 | S2.3, S3.6 | |
| SC8 | Switch from `SYN-CT-001` (2026-01-10) to `SYN-CT-002` (2026-06-10) with a slow second load | S1, S2 | C4, C5 | |
| SC9 | Report text "2 cm nodule, right upper lobe" confirmed by the user | S4 | S4.1, S4.2, S4.3, C2 | |
| SC10 | Report finding says right kidney; mesh side for that region is left | S4 | S4.4 | |
| SC11 | Finding from a report dated 2026-06-10 while mesh `SYN-CT-001` (2026-01-10) is shown | S4 | S4.5, S4.7 | |
| SC12 | Template and personal side by side, both themes and colour-blind simulation | S3 | S3.1, S3.2, S3.4, S3.5, C7 | |

## 5. Wording to judge (VI / EN, existing keys)
| Key | VI | EN |
| --- | --- | --- |
| ctViewer.title | Lát cắt CT (minh họa) | CT slices (illustration) |
| ctViewer.disclaimer | Chỉ để minh họa — không phải kết quả đọc ảnh y khoa. | Illustration only — not a medical image reading. |
| ctViewer.canvasLabel | Hình minh họa, lát {n} / {total}. Dùng phím mũi tên lên xuống để đổi lát cắt. | Illustration, slice {n} of {total}. Use the up and down arrow keys to change slice. |
| ctMesh.title | Mô hình 3D dựng từ ảnh CT của bạn | 3D model built from your CT scan |
| ctMesh.disclaimer | Hình minh họa dựng từ ảnh chụp của bạn — không phải chẩn đoán | Illustration built from your scan — not a diagnosis | <!-- claims-ok -->
| ctMesh.stub | Mô hình 3D này chưa sẵn sàng nên chưa hiển thị. | This 3D model is not available yet, so nothing is shown. |
| ctMesh.unknown | {n} phần của mô hình không khớp với vùng cơ thể nào và đã được ẩn. | {n} part(s) of the model could not be matched to a body region and are hidden. |

Missing copy the CSO may want before release (none exists yet): template-fallback label (CS-072), registration fallback line (S2.3), `image_derived` provenance label (S4.1), orientation marker labels (S1.1).

## 6. Reviewer sign-off (pending-CSO, left blank)
| Role | Name | Date | Screens reviewed | Decision (approve / approve with changes / reject) | Signature |
| --- | --- | --- | --- | --- | --- |
| Clinical Safety Officer | | | | | |
| Clinician reviewer (optional) | | | | | |
| UX/UI designer (wording, colour) | | | | | |
| Frontend engineer (evidence provider) | | | | | |
