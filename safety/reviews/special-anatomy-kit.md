# Special-anatomy review kit: organ status, devices, variants, templates, conflicts

Prepared for the Clinical Safety Officer (human reviewer). Task S18-T178. This kit **contains no approval**: every Approve / Change / Reject box is empty on purpose, and the acceptance item "signed" stays pending until the human CSO fills them in. The kit changes no code.
Spec: `docs/ux/special-anatomy-spec.md` (#207, draft v0.1, see its "Contract reconciliation" section). Code: API enums `apps/api/src/medilens/modules/patient/domain/models.py` (#220); viewer `apps/web/src/features/viewer/variants.ts`, `SpecialAnatomyPanel.tsx`, `core/BodyMap2D.tsx`, `core3d/Scene3D.tsx`, copy `viewerSpecial` in `apps/web/messages/{vi,en}.json` (PR #228, open when this kit was written); assets `packages/anatomy-assets/templates/{male,female,child}/body.glb`, `glb/devices.glb` (#208); source merge `apps/api/src/medilens/modules/clinical/domain/models.py::merge_sources` (#210).
Hazards: HZ-001, HZ-002, HZ-003, HZ-009, HZ-010, HZ-011, HZ-022 and the new drafts HZ-025 (spec HZ-P1), HZ-026 (HZ-P2), HZ-027 (HZ-P3) in `safety/hazard-log.csv`. Rules: BR-013, BR-015, BR-020, BR-040, BR-042, BR-044.

## 1. How to read a card
Each card lists: what the user sees (exact VI/EN copy from `viewerSpecial`, 3D and 2D treatment), the hazards it controls, what is NOT shown (BR-042), the evidence (test names), and questions. Tick one box per question and add a note; "Change" needs a numbered change. Everything comes from a **confirmed** anatomy item (`source` = `record` or `patient_reported`); the viewer infers nothing from images, findings or size.

Common to every list row: the `SpecialAnatomyPanel` text list, legend (shape symbol + text, never colour only), and `aria-label` on the 2D shape carry the same words. No state uses a severity colour. `{region}` is the region name from `viewer.regions.*`; `{year}` appears only when `since_year` is set.

## 2. Open safety notes (from code reviews; the CSO should rule on each)
| # | Note | Where | Today | Card |
| --- | --- | --- | --- | --- |
| N1 | A finding on a ghosted (resected or absent) organ must stay visible with "check against your record" | spec 3.2; #228 review | 3D and 2D drop the finding colour on the ghost; no "check against your record" copy exists; the finding row elsewhere has no mismatch text | C18 |
| N2 | `transplanted` and `partial` have no 3D cue | `Scene3D.tsx` | 3D draws the normal mesh; only the panel list, legend and 2D (normal outline / long dash) carry the state | C3, C4 |
| N3 | The API accepts group region nodes (`body`, `organs`, `sys_*`) as `region_code` | `patient/infra/regions.py` shortcut comment | Viewer never places a glyph on a group node (list only, test below); an organ status on a group node only appears in the list | C5-C10 |
| N4 | False-positive conflict warnings across sources | `merge_sources` shortcut: organ family only, side token stripped | A patient text "pain in left kidney" vs a record finding on the right kidney is flagged even when both are true | C19 |
| N5 | Scale clamp 0.6-1.2 and reference sizes are proposals | `variants.ts` `REF`, `ratio` | Whole model, organs included, is scaled; the spec said weight widens only the body shell | C16, C17 |
| N6 | `patient_reported` anatomy items are drawn like record items and labelled "(per your record)" | `variants.ts` ignores `source` | BR-040 / HZ-011 styling is not applied to anatomy items | all |
| N7 | Device kinds: `pacemaker` and `icd` share one glyph; `plate_screw` has glyph and copy but no API kind; `implant` and `other` share "implanted device" | `GLYPH` map, `DeviceKind` | see spec reconciliation | C5-C10 |

## 3. Organ status cards

### C1 `resected`
- **User sees.** List: VI "{region}: đã cắt bỏ (theo hồ sơ{, year})" / EN "{region}: removed (per your record{, year})". Legend ◌ VI "Viền chấm: không có (theo hồ sơ)" / EN "Dotted outline: not present (per record)". 3D: template mesh kept in place as a neutral wireframe at opacity 0.35, no finding colour. 2D: same shape, no fill, dotted stroke `2 2`, focusable, `aria-label` = the list text.
- **Hazards.** HZ-010, HZ-025, HZ-001 (only the stated side is ghosted).
- **Not shown.** No reason, date beyond the year, consequence, lost function or advice.
- **Evidence.** `variants.test.ts` "ghosts resected and congenitally absent organs; transplanted/partial stay visible but labelled"; `SpecialAnatomyPanel.test.tsx` "labels every state in text, adds the scaled-template note and a legend" (EN), "renders in Vietnamese", "draws a resected organ as a dotted, unfilled, labelled ghost"; `TimelineScreen.test.tsx` "shows the special-anatomy panel when the profile has a confirmed organ status"; API `apps/api/tests/patient/test_anatomy.py`.

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q1.1 Is a wireframe ghost (3D) and dotted outline (2D) clear enough that the organ is not present? | [ ] | [ ] | [ ] | |
| Q1.2 Is "removed (per your record)" / "đã cắt bỏ (theo hồ sơ)" acceptable wording? | [ ] | [ ] | [ ] | |
| Q1.3 The ghost applies at every timeline date (no "before the year" state yet). Acceptable for now? | [ ] | [ ] | [ ] | |

### C2 `absent_congenital`
- **User sees.** List VI "{region}: không có từ khi sinh (theo hồ sơ{, year})" / EN "{region}: absent from birth (per your record{, year})". Same ghost, legend and 2D as C1.
- **Hazards.** HZ-010, HZ-025.
- **Not shown.** No cause, no syndrome, no comparison with typical anatomy.
- **Evidence.** As C1 (`variants.test.ts` uses `spleen` absent_congenital).

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q2.1 Same ghost as `resected`: does the user need to tell them apart on the body, or is the list text enough? | [ ] | [ ] | [ ] | |
| Q2.2 Wording "absent from birth" / "không có từ khi sinh" | [ ] | [ ] | [ ] | |

### C3 `transplanted`
- **User sees.** List VI "{region}: đã ghép (theo hồ sơ{, year})" / EN "{region}: transplanted (per your record{, year})". Legend ⇄ VI "Cơ quan được ghép" / EN "Transplanted organ". 2D: unfilled outline, solid stroke, `aria-label` = list text. **3D: normal mesh, no cue (N2).**
- **Hazards.** HZ-010 (organ wrongly ghosted), HZ-003.
- **Not shown.** No donor, rejection, organ function or medication.
- **Evidence.** `variants.test.ts` (status kept, legend `transplanted`); `SpecialAnatomyPanel.test.tsx` "Liver: transplanted (per your record)".

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q3.1 Is list + legend + 2D outline enough while 3D has no cue, or is a 3D glyph required before release? | [ ] | [ ] | [ ] | |
| Q3.2 Wording "transplanted" / "đã ghép" | [ ] | [ ] | [ ] | |

### C4 `partial`
- **User sees.** List VI "{region}: một phần đã cắt bỏ (theo hồ sơ{, year})" / EN "{region}: partly removed (per your record{, year})". Legend ◐ VI "Một phần đã cắt bỏ (viền gạch dài)" / EN "Partly removed (long-dash outline)". 2D: long dash `10 2 2 2`, no fill. **3D: normal mesh, no cue (N2); no carved shape.**
- **Hazards.** HZ-010, HZ-002 (which part is not drawn).
- **Not shown.** Which part was removed (unless a child region is named), how much, why.
- **Evidence.** `variants.test.ts` (status `partial`, legend `partial`).

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q4.1 Same 3D gap as C3: accept for beta or require a cue? | [ ] | [ ] | [ ] | |
| Q4.2 Is the long-dash outline distinct enough from the `spread` dash `6 3`? | [ ] | [ ] | [ ] | |

## 4. Device cards
Shared treatment: one neutral glyph per kind from `glb/devices.glb` (`aux_device_<kind>`), billboarded at the centre of the nearest organ mesh at or above `region_code` in the region tree, lifted toward the camera, constant size; never a severity colour, no animation. List VI "{region}: {device}" / EN "{region}: {device}". If the organ is a parent of the named region, the row adds VI "vị trí gần đúng" / EN "approximate location" and the legend adds ≈ VI "Vị trí gần đúng: hiển thị tại cơ quan gần nhất" / EN "Approximate location: shown at the nearest organ". No organ mesh up the tree (coronary arteries, teeth, joints, group nodes): list only, VI "{region}: {device}, chưa đặt được lên hình cơ thể" / EN "{region}: {device}, site not placed on the body". 2D draws no device glyph today; the list carries it.
Shared hazards: HZ-026, HZ-002, HZ-003. Shared not shown: brand, model, battery, working state, position check, device warnings, instructions.
Shared evidence: `variants.test.ts` "maps device kinds to glyphs and anchors imprecise locations through the region tree" (icd on heart, stent on `cor_lad` list only, other on `heart_lv` approximate, joint on group node `organs` list only); `SpecialAnatomyPanel.test.tsx` (legend, axe); `tests/assets/test_glb_regions.py::test_device_glyphs_and_variant_names`.

| Card | API `kind` | Glyph / copy key | VI | EN | Placement in practice |
| --- | --- | --- | --- | --- | --- |
| C5 | `pacemaker` | `pacemaker_icd` | máy tạo nhịp / ICD (theo hồ sơ) | pacemaker / ICD (per your record) | heart |
| C6 | `icd` | `pacemaker_icd` | same as C5 | same as C5 | heart |
| C7 | `stent` | `stent` | stent (theo hồ sơ) | stent (per your record) | list only for coronary/aorta (no mesh); organ if named |
| C8 | `joint_replacement` | `joint_replacement` | khớp nhân tạo (theo hồ sơ) | joint replacement (per your record) | list only (no joint regions in the body tree) |
| C9 | `dental_implant` | `dental_implant` | cấy ghép răng (theo hồ sơ) | dental implant (per your record) | list only on the body; odontogram `implant` state is separate (D79 kit) |
| C10 | `implant`, `other` | `other_implant` | thiết bị cấy ghép (theo hồ sơ) | implanted device (per your record) | nearest organ, often approximate |
| (none) | no API kind | `plate_screw` | nẹp, vít (theo hồ sơ) | plate and screws (per your record) | unreachable today (N7) |

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q5.1 One glyph and label "pacemaker / ICD" for both `pacemaker` and `icd`: acceptable? | [ ] | [ ] | [ ] | |
| Q5.2 Is a billboard marker at the organ centre clearly a marker, not the device position or size? | [ ] | [ ] | [ ] | |
| Q5.3 Showing a sub-region device at the parent organ with "approximate location": acceptable, or list only? | [ ] | [ ] | [ ] | |
| Q5.4 List-only for stents, joints and teeth: acceptable for beta? | [ ] | [ ] | [ ] | |
| Q5.5 `implant` and `other` both read "implanted device": acceptable? | [ ] | [ ] | [ ] | |
| Q5.6 2D has no device glyph (list only): acceptable? | [ ] | [ ] | [ ] | |
| Q5.7 Group region nodes accepted by the API (N3): require the API to reject them? | [ ] | [ ] | [ ] | |

## 5. Variant cards
Shared treatment: banner (`role=note`, above the list, not dismissable) VI "Cấu trúc cơ thể của bạn khác với hình mẫu. Hình minh họa có thể không khớp, hãy xem sơ đồ 2D và danh sách." / EN "Your anatomy differs from the model. The illustration may not match; see the 2D diagram and the list." plus one list row. The template is never mirrored or replaced; no variant mesh exists yet (no `__variant_` mesh in the GLBs). Variant items carry no `region_code` or side.
Shared hazards: HZ-025, HZ-001, HZ-002, HZ-003. Shared not shown: what the variant means, risk, comparison with typical anatomy, any variant guessed from a finding or image.
Shared evidence: `variants.test.ts` "variants give a banner; dextrocardia prefers 2D; nothing is ghosted or mirrored"; `SpecialAnatomyPanel.test.tsx` (banner `role=note`, "one kidney (per your record)").

| Card | `code` | VI | EN | Extra behaviour |
| --- | --- | --- | --- | --- |
| C11 | `situs_inversus` | bố trí tạng đảo ngược (theo hồ sơ) | mirrored organ layout (per your record) | opens 2D first, reason VI "Đang mở sơ đồ 2D trước vì hồ sơ của bạn ghi nhận bố trí tạng khác thường." / EN "Opening the 2D diagram first because your record notes a different organ layout." |
| C12 | `dextrocardia` | tim nằm bên phải (theo hồ sơ) | heart on the right side (per your record) | 2D first, same reason |
| C13 | `single_kidney` | chỉ có một thận (theo hồ sơ) | one kidney (per your record) | banner and list only; no ghost (no side on the item) |
| C14 | `horseshoe_kidney` | thận hình móng ngựa (theo hồ sơ) | horseshoe-shaped kidney (per your record) | banner and list; standard kidneys drawn |
| C15 | `other` | biến thể giải phẫu khác (theo hồ sơ) | other anatomical variant (per your record) | banner and list; `note` text is not shown |

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q6.1 Banner wording and placement (above the list, collapsible later) | [ ] | [ ] | [ ] | |
| Q6.2 2D first for situs inversus and dextrocardia, user can still switch to 3D: acceptable? | [ ] | [ ] | [ ] | |
| Q6.3 `single_kidney` draws both kidneys normally (banner only): acceptable, or require a side field to ghost one? | [ ] | [ ] | [ ] | |
| Q6.4 `horseshoe_kidney` without a variant mesh (banner only) | [ ] | [ ] | [ ] | |
| Q6.5 Is "mirrored organ layout" understandable for situs inversus? | [ ] | [ ] | [ ] | |

## 6. Template cards

### C16 Scaled template (adult male / female)
- **User sees.** Under the viewer: VI "Hình minh họa theo nhóm: {nhóm}" / EN "Illustration for group: {group}" (groups VI "người lớn nam", "người lớn nữ" / EN "adult male", "adult female"), and when a template or scale is used VI "Mô hình được co giãn từ hình mẫu nên không phải cơ thể chính xác của bạn. Kích thước cơ quan chỉ mang tính minh họa." / EN "The model is scaled from a template, so it is not your exact body. Organ sizes are illustrative." 3D: template GLB, whole model scaled by height (vertical) and weight (horizontal) ratio to a reference size, each clamped 0.6-1.2. Fallback without sex and age: VI "Chưa có thông tin hồ sơ cá nhân, đang dùng hình mẫu chung" / EN "No profile details yet, using a general model". 2D: unchanged silhouette.
- **Hazards.** HZ-027, HZ-003.
- **Not shown.** No height, weight, BMI, "normal size", growth or build judgement.
- **Evidence.** `variants.test.ts` "uses the default template and no scale without profile data", "picks template by sex and age; under 18 is child", "scales by height and weight, clamped to 0.6..1.2"; `SpecialAnatomyPanel.test.tsx` ("not your exact body"); `tests/assets/test_glb_regions.py::test_templates_share_body_names_and_budget`.
- **Reach today.** The profile API does not send sex, age, height or weight, so every user sees the general template and the fallback line.

### C17 Child template
- **User sees.** Group VI "trẻ em" / EN "child" for any age under 18 (one band, the spec proposed three), plus the scaled note; reference size 130 cm / 30 kg.
- **Hazards.** HZ-027, HZ-002 (adult-like organ proportions on a young child).
- **Not shown.** Growth percentile, age comparison.
- **Evidence.** As C16 (`ageYears: 9` cases).

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q7.1 Template note and scaled note wording | [ ] | [ ] | [ ] | |
| Q7.2 Clamp 0.6-1.2 and reference sizes (N5): set the final numbers | [ ] | [ ] | [ ] | |
| Q7.3 Weight also widens the organs (spec said shell only): acceptable? | [ ] | [ ] | [ ] | |
| Q7.4 One child band 0-17 with a single reference size: acceptable for beta? | [ ] | [ ] | [ ] | |

## 7. Cross-cutting cards

### C18 Finding on a ghosted organ
- **User sees today.** The finding's region is drawn as the ghost (C1/C2) with no severity colour; the finding keeps its normal row in the findings list, with no mismatch text. The spec copy VI "Cần kiểm tra lại với hồ sơ" / EN "Check against your record" is **not implemented** (N1).
- **Hazards.** HZ-025, HZ-010, HZ-002. Cause: record contradiction or a finding dated before the resection.
- **Not shown.** Which source is right; no guess that the finding is old.
- **Evidence.** None yet for the warning; ghost precedence in `BodyMap2D.tsx` (`ghost` wins over severity) and `Scene3D.tsx`. Planned control CS-051 in `safety/hazard-log.csv` HZ-025.

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q8.1 Must the finding stay visible (on the ghost or beside it) with "check against your record" before beta? | [ ] | [ ] | [ ] | |
| Q8.2 Wording "Check against your record" / "Cần kiểm tra lại với hồ sơ" | [ ] | [ ] | [ ] | |

### C19 Sources disagree
- **API behaviour.** `merge_sources` (BR-044) compares findings per organ family (side stripped). Record beats image-derived beats patient-reported. Nothing is dropped: the loser is kept as `conflict = "superseded"`, the winner `"preferred"`, equal precedence `"unresolved"` for both, with `conflicts_with` ids. Exposed on `GET /v1/profiles/{id}/findings`.
- **User sees today.** Nothing yet: the web client does not read `conflict`, and no "sources disagree" copy exists. The superseded finding stays in the data, so it must stay visible when the UI lands.
- **Hazards.** HZ-011, HZ-002, HZ-001.
- **Not shown.** Which source is medically correct; superseded items are never hidden.
- **Evidence.** `apps/api/tests/clinical/test_source_merge.py` `test_record_beats_patient_reported_br044_example`, `test_image_derived_beats_patient_reported`, `test_same_source_conflict_keeps_both_and_warns`, `test_no_conflict_unchanged`, `test_api_exposes_mismatch`.

| Question | Approve | Change | Reject | Note |
| --- | --- | --- | --- | --- |
| Q9.1 Precedence record > image-derived > patient-reported, losers kept as superseded | [ ] | [ ] | [ ] | |
| Q9.2 False positives across sources (N4): accept a warning that may show when both are true, or require region-tree comparison first? | [ ] | [ ] | [ ] | |
| Q9.3 Superseded findings stay visible in the list with a "sources disagree" tag (copy to be written): required? | [ ] | [ ] | [ ] | |
| Q9.4 `patient_reported` anatomy items labelled "(per your record)" (N6): require "you described" styling? | [ ] | [ ] | [ ] | |

## 8. Screenshots (not attached; no browser here)
Capture per the D79 kit section 5 (`safety/reviews/D79-tooth-palette-review-kit.md`): synthetic profile only, VI and EN, light and dark, 3D and 2D, one shot per card C1-C17, plus C18/C19 once implemented. The synthetic case in `SpecialAnatomyPanel.test.tsx` (resected left kidney 2020, transplanted liver, partial right lung, pacemaker, stent, other device, single kidney, child) covers most cards in one profile.

## 9. Outcome
CSO decision: [not decided]. Signed: [pending]. Follow-ups after decisions (not done here): copy changes via PR, hazard-log status for HZ-025 to HZ-027, CS-051 implementation, clinical safety case update (`safety/CSC.md`).
