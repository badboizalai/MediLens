# Special anatomy display spec: templates, organ status, devices, variants

Task S18-T171. Owner: medilens-ux-ui-designer (taste-skill, clinical-safety lens). Reviewer: clinical-safety-officer (human; plan 27.6 requires CSO approval of every display). Status: draft v0.1, **not approved**.
Source: plan section 27 (`docs/plan/project-plan.en.md` 27.1, 27.2, 27.4; VI: `project-plan.vi.md` section 27). Feeds S18-T172 (assets), T173 (viewer), T174 (backend fields), T178 (CSO kit). Complements `docs/ux/specs/viewer-states.md` (shared legend, source styling, state vocabulary).
Rules: BR-013, BR-015, BR-020, BR-040, BR-042 (illustration only: no measurement, no automated detection, no diagnosis). Copy keys below are **proposed**; none exist yet in `apps/web/messages/`.

## 1. Principles

1. Never draw a wrong location with confidence (plan 27). When the record does not say, show less, not a guess.
2. Everything shown comes from a **confirmed** record field (BR-013). The viewer never infers a status, device or variant from an image, from a finding or from a size.
3. Never colour only (BR-020, HZ-009): each treatment pairs a **shape cue** (outline style or glyph) with a **text label** that also sits in the list and in `aria-label`. Colour is a bonus, never the carrier.
4. These states reuse **no severity colour** (HZ-022). They use neutral tokens (`brand.surfaceMuted`, `textMuted`). A removed organ is not "mild", a device is not "severe".
5. Wording describes what the record says ("per your record"), never what the person "has" or what it means. Meaning goes to the treating doctor.
6. The text list is the accessible equivalent of every picture (viewer-states 1.4). 2D is always available; 3D falls back to 2D with a reason.

## 2. Data fields proposed for backend (T174)

Plan 27.4 names `organ_status`, `variant_code`, `device_type`, `template_id`. This spec refines them into three enums and one profile field. All values are closed enums; unknown text from the record maps to `unspecified` and is shown only in the list, never on the body (BR-015).

| Field | Where | Type / values | Notes |
| --- | --- | --- | --- |
| `organ_status` | organ_states (per `region_code`, per point in time) | `present` (default), `resected`, `transplanted`, `absent_congenital`, `partial`, `unknown` | Plan 27.4 lists `removed`, `absent_congenital`, `transplanted`, `implant_present`. This spec maps `removed` to `resected` (plan 27.1 row 2 uses `removed/absent`), adds `partial` and `unknown`, and moves `implant_present` to `devices` so one organ can carry a status and a device at once. T174 confirms naming. |
| `organ_status_detail` | organ_states | enum `none`, `side_not_stated`; optional `source_text` (never rendered as a claim) | `partial` names which part only if the record names a child `region_code`. |
| `status_date` | organ_states | date or null, precision `year`/`month`/`day` | Drives the timeline (row 9). Null means "date not stated". |
| `devices[]` | organ_states or `device_findings` | `{ device_type, region_code, laterality, date, source_ref }` | One row per device. |
| `device_type` | in `devices[]` | `pacemaker_icd`, `stent`, `joint_replacement`, `dental_implant`, `plate_screw`, `other_implant`, `unspecified` | `pacemaker_icd` is one glyph (records often say only "pacemaker"). Coronary and other stents share `stent`; the site comes from `region_code`. |
| `variants[]` / `variant_code` | organ_states | `situs_inversus`, `single_kidney`, `horseshoe_kidney`, `supernumerary_tooth`, `other_variant` | `single_kidney` is a variant only when the record says congenital; after surgery it is `organ_status = resected`. `other_variant` has no mesh and always uses the banner. |
| `template_id` | patient_profiles | `adult_male`, `adult_female`, `child_0_4`, `child_5_11`, `child_12_17`, `adult_neutral` | Plan 27.1 says "3 child age bands"; the band edges here are a proposal for the Clinical Informaticist. Missing sex or birth year falls back to `adult_neutral` (the single MVP template). |
| `scale` | patient_profiles | `height_cm`, `weight_kg` plus derived `scale_xyz` | Clamped (see 3.1). Never shown as a number on the body. |
| `precision`, `laterality` | body_findings | already in plan 27.2 / HZ-001 | Rows 6 and 7 reuse them unchanged. |

## 3. Display rules per type

Naming for visuals is in section 5. "Ghost" = the template mesh for that `region_code` kept in place, drawn as a 1.5 px dotted outline with no fill and opacity 0.35 (2D: same shape, dotted stroke `2 2`, `currentColor`). Finding colours are never drawn on a ghost.

### 3.1 Template by sex and age, height and weight (plan row 1)

| Aspect | Rule |
| --- | --- |
| Data | `template_id`, `scale` |
| 3D | Load the template GLB for `template_id`. Scale uniformly by height ratio, organs by the same factor (landmark-based scaling is T172/T173 detail). Weight only widens the surface (`body`) mesh within the clamp; organ meshes do not change. |
| Clamp | Height 50 to 210 cm, weight 3 to 200 kg; outside the range, clamp. Scale factor limited to 0.6 to 1.2 of the template. These are proposals; the artist and CSO set the final numbers. |
| 2D | Adult SVG for adults, child SVG for child bands; sex only changes the silhouette. The region outline, not size, carries meaning. |
| Label / legend | None per organ. One small line under the viewer: VI "Hình minh họa theo nhóm: {nhóm}" / EN "Illustration for group: {group}" (`viewer.template.note`). Groups: VI "người lớn nam", "người lớn nữ", "trẻ em" / EN "adult male", "adult female", "child". |
| Fallback | Missing sex/birth year: `adult_neutral` and line VI "Chưa có thông tin hồ sơ cá nhân, đang dùng hình mẫu chung" / EN "No profile details yet, using a general model" (`viewer.template.fallback`). |
| Accessibility | The line is page text, read in the viewer summary. No information is conveyed by body shape. |
| Interaction | Link VI "Cập nhật hồ sơ" / EN "Update profile" opens the profile. Changing the profile swaps the template and keeps the selection. |
| Not shown | No BMI, no "normal size", no comparison to a standard, no growth or weight judgement. Organ size on screen is **illustrative, not the person's size** (BR-042). |
| Hazards | HZ-002, HZ-003; **proposed** HZ-P3 (section 6). |

### 3.2 Organ status (plan row 2, plus partial and transplanted)

Applies to any `region_code` that has an organ mesh (kidney, lung, liver, spleen, stomach, bladder, thyroid, colon, heart) and, in 2D, any drawn region. Teeth: see the dental line below.

| `organ_status` | 3D | 2D | Glyph (shape cue) | Label VI / EN (`viewer.organStatus.*`) | Legend entry |
| --- | --- | --- | --- | --- | --- |
| `present` | Normal mesh | Normal | none | none (no label, no noise) | none |
| `resected` | Template mesh **hidden**, ghost shown | Dotted outline, no fill | minus-in-circle at centroid | "đã cắt bỏ (theo hồ sơ{, ngày})" / "removed (per your record{, date})" | Dotted outline = "Not present (per record)" |
| `absent_congenital` | Ghost, same as above | Same | minus-in-circle | "không có từ khi sinh (theo hồ sơ)" / "absent from birth (per your record)" | Same entry |
| `transplanted` | Mesh shown **normally** at the template position, plus glyph and tag | Normal outline plus glyph | arrows-swap icon | "đã ghép (theo hồ sơ{, ngày})" / "transplanted (per your record{, date})" | "Transplanted organ" |
| `partial` | Mesh shown normally with a long-dash outline; never carve a shape | Long dash `10 2 2 2` (the `6 3` dash is reserved for `spread` in viewer-states) | half-filled circle | "một phần đã cắt bỏ (theo hồ sơ)" / "partly removed (per your record)" | "Partly removed" |
| `unknown` | Treated as `present`, no label on the body; the list row says VI "tình trạng cơ quan chưa rõ" / EN "organ status not stated" | same | none | list only | none |

Common rules:
- **Findings on a hidden organ.** A finding mapped to a `resected` or `absent_congenital` region (record contradiction or stale date) is not drawn on the ghost. It is listed under VI "Cần kiểm tra lại với hồ sơ" / EN "Check against your record" with a mismatch warning (BR-044 spirit). The ghost stays.
- **Date.** Show "{, date}" only when `status_date` exists; otherwise omit the clause. The timeline (row 9) swaps ghost and normal by the selected date: before the date the organ is normal, after it is the ghost.
- **Paired organ.** Only the stated side is a ghost (`kidney_l` vs `kidney_r`). `side_not_stated` ghosts nothing on the body and lists "side not stated" (HZ-001).
- **Interaction.** Hover, focus and tap on the ghost show the label as a tooltip; the label is also a list row and the `aria-label`. The ghost is focusable like a coloured region (`tabIndex=0`, `role=img`). Selecting it opens only the reviewed knowledge article for the term, if one exists.
- **Dental.** A missing tooth uses the existing odontogram hook `.tooth[data-state="missing"]` (ghost style; label VI "răng đã mất (theo hồ sơ)" / EN "tooth missing (per your record)"). The chart does not separate extracted from congenital unless the record does (`absent_congenital`).
- **Not shown.** No reason, no "why", no consequence, no lost function, no advice. Transplant: no donor, no rejection, no organ function.
- **Hazards.** HZ-010 (resected organ still drawn), HZ-001, HZ-002; contradiction with findings relates to HZ-011 and **proposed** HZ-P1.

### 3.3 Implanted devices (plan row 3)

| `device_type` | Glyph (3D = low-poly icon, 2D = same icon as SVG, 24 px min) | Attached to | Label VI / EN (`viewer.device.*`) |
| --- | --- | --- | --- |
| `pacemaker_icd` | rounded rectangle with one wire | `heart` (marker at the heart; the wire is drawn only to `heart_rv` when the record names it) | "máy tạo nhịp / ICD (theo hồ sơ)" / "pacemaker / ICD (per your record)" |
| `stent` | open mesh tube | the stated `region_code` (e.g. `coronary_arteries`, `aorta`); site not stated: list only | "stent (theo hồ sơ)" / "stent (per your record)" |
| `joint_replacement` | ball-and-socket | the stated joint region code; not stated: list only | "khớp nhân tạo (theo hồ sơ)" / "joint replacement (per your record)" |
| `dental_implant` | screw-in-socket | `tooth_NN` (odontogram hook `data-state="implant"`) | "cấy ghép răng (theo hồ sơ)" / "dental implant (per your record)" |
| `plate_screw` | plate with two screws | the stated bone region | "nẹp, vít (theo hồ sơ)" / "plate and screws (per your record)" |
| `other_implant` / `unspecified` | plain diamond | stated region, or list only | "thiết bị cấy ghép (theo hồ sơ)" / "implanted device (per your record)" |

Rules:
- **Style.** One neutral glyph colour (`textMuted` on a `surfaceMuted` disc, 2 px outline), one fixed shape per type. The glyph never changes with severity. No red, no animation, no glow.
- **Placement.** At the centroid of the attached region, billboarded in 3D (faces the camera, constant screen size so it does not hide the organ), offset to the stated side. It is a *marker*, not a model of the device: true shape, size and exact position are not drawn.
- **Combination.** Several devices on one region stack as a numbered cluster ("2 devices") with a popover list; glyphs never overlap silently. A device in a `resected` region is shown, plus the check warning from 3.2.
- **Legend** (`viewer.legend.devices`): the glyphs present on screen, each with its label, placed like the severity key.
- **Interaction.** Focusable; tooltip/popover = label + date if known + link "Source: your record" to the source snippet (CS-003). Toggle VI "Hiện thiết bị cấy ghép" / EN "Show implanted devices", on by default. No device information card (no model, no safety guidance).
- **Accessibility.** Shape differs per type, plus a text label; the list names every device. `aria-label` = label + region name.
- **Not shown.** No brand or model, no battery, no working state, no position check, no warnings about the device, no instructions.
- **Hazards.** **Proposed** HZ-P2 (glyph misread as exact position or working state); HZ-002 for the attached region; HZ-003.

### 3.4 Anatomical variants (plan row 4)

| `variant_code` | Treatment | Label VI / EN (`viewer.variant.*`) |
| --- | --- | --- |
| `situs_inversus` | **No variant mesh in v1.5.** Keep the template, show the banner, **default to 2D**. Findings stay at the record's stated side and are listed with the side text; the viewer never mirrors the model by itself. A mirrored template is a T172 stretch only. | banner (below) + "bố trí tạng đảo ngược (theo hồ sơ)" / "mirrored organ layout (per your record)" |
| `single_kidney` | Ghost for the missing side (as `absent_congenital`) when the side is stated. Side not stated: banner and list only. | "chỉ có một thận (theo hồ sơ)" / "one kidney (per your record)" |
| `horseshoe_kidney` | Variant mesh `kidney_l__variant_horseshoe_kidney` replaces `kidney_l` and `kidney_r` **only if the asset exists**; otherwise template plus banner. | "thận hình móng ngựa (theo hồ sơ)" / "horseshoe-shaped kidney (per your record)" |
| `supernumerary_tooth` | Odontogram only: an extra tooth is **not** drawn (no FDI code for it); list row with the record's tooth wording and the banner in the dental view. | "răng thừa (theo hồ sơ)" / "extra tooth (per your record)" |
| `other_variant` | Template plus banner; list row with `source_text` as a quote. | banner only |

**Banner** (`viewer.variant.banner`, above the viewer, persistent, `role=note`, not an alert): VI "Cấu trúc cơ thể của bạn khác với hình mẫu. Hình minh họa có thể không khớp, hãy xem sơ đồ 2D và danh sách." / EN "Your anatomy differs from the model. The illustration may not match; see the 2D diagram and the list." Button VI "Xem sơ đồ 2D" / EN "View 2D diagram".
- **Legend.** A variant badge (info icon + short label) next to the affected region; shown only with a variant mesh or ghost.
- **Interaction.** The 3D/2D switch remembers the choice. The banner cannot be dismissed while a variant is present; it can collapse to one line.
- **Accessibility.** The banner is text in reading order before the viewer; the badge carries text; never colour only.
- **Not shown.** No explanation of what the variant means, no risk, no comparison with "normal", no variant guessed from a finding or an image.
- **Hazards.** HZ-001 (side), HZ-002, HZ-003; **proposed** HZ-P1.

### 3.5 Rows 5 to 9 (no new visuals, included so the table is complete)

| # | Rule | Display |
| --- | --- | --- |
| 5 Deformation | Never deform the mesh. The lesion marker is drawn on the standard-size organ. A size is shown only as the **record's own text** `size_mm`: VI "khoảng {n} mm theo hồ sơ" / EN "about {n} mm per your record", beside the marker. The viewer does not measure or compute it. | Marker + recorded value |
| 6 Precision | `exact`/`segment`: tint the child; `organ`: whole organ; `system`/`body_part`: faint large area. Label VI "vị trí gần đúng" / EN "approximate location" (`viewer.approximate`). Confidence below 0.6: `unmapped`, listed apart (BR-015). | Faint area + label |
| 7 Unknown side | Tint both sides faintly with the row 6 label plus VI "không rõ bên" / EN "side not stated"; the review screen asks the user to confirm. Never pick a side. | Warning + question |
| 8 CT differs | Separate "your CT" layer and compare switch (v2). Label VI "Từ CT của bạn" / EN "From your CT". If registration error exceeds the threshold, show only that mode (plan 27.3). Not in phase B. | Separate layer |
| 9 Time | The timeline slider applies `organ_status`, `devices[].date` and `status_date` at the selected date; entries without a date show "date not stated" at every point. | Slider |

## 4. Coverage table (acceptance: every plan 27.1 row has a display rule)

| # | Plan 27.1 mismatch | Data field(s) | Display rule | Phase (plan 27.5) |
| --- | --- | --- | --- | --- |
| 1 | Build, sex, age | `template_id`, `scale` | 3.1 | A: one template; B: library |
| 2 | Removed or absent organ | `organ_status` (`resected`, `absent_congenital`, `partial`, `transplanted`), `status_date` | 3.2 | B |
| 3 | Implanted devices | `devices[]`, `device_type` | 3.3 | B |
| 4 | Anatomical variant | `variants[]`, `variant_code` | 3.4 | A: banner and list; B: mesh where one exists |
| 5 | Deformation from disease | `size_mm` | 3.5 | A |
| 6 | Location detail mismatch | `precision`, `mappingConfidence` | 3.5 | A |
| 7 | Unknown side | `laterality = unknown` | 3.5 | A |
| 8 | User's CT differs | `registration_error_mm` | 3.5 | C (v2) |
| 9 | Change over time | encounter date, `status_date` | 3.5 | B |

Test hook (plan 27.6): one viewer screenshot per value of rows 2 to 4 (resected, congenital, transplanted, partial, each device type, each variant) in light and dark, 2D and 3D; the 30-record synthetic "special anatomy" set uses these enums.

## 5. region_code and asset naming proposal (T172, T173)

Constraints from the repo: mesh/node names equal a `region_code` from `data/terminology/region-tree.v1.yaml`, with optional `__lod1` suffix (`packages/anatomy-assets/README.md`). `tests/assets/test_glb_regions.py` asserts every mesh base name is a region code and every mesh has a LOD1. `.claude/skills/medilens-frontend-engineer/scripts/check_glb_regions.py` fails on names that are neither expected nor in `--allow-extra`. 2D ids use the `aux_` prefix for non-region ids.

| Thing | Name | Rationale |
| --- | --- | --- |
| Hideable organ and ghost | The **existing** `region_code` mesh (e.g. `kidney_l`). No extra mesh: the viewer hides it or restyles the same mesh as a ghost. | No new regions; the ghost sits at the exact template position. |
| 2D outline state | Same element id; viewer sets `data-state="resected"` etc. (same hook style as `.tooth[data-state]`) | Matches the odontogram convention; no inline fill. |
| Device glyph (3D and 2D) | `aux_device_<device_type>`: one reusable glyph per type in `glb/glyphs.glb` and `svg/glyphs.svg`; instances are placed by the viewer at the region centroid, not baked into the body. | Glyphs are not regions, so they stay out of the region tree; `aux_` is the existing non-region prefix. |
| Variant meshes | `<region_code>__variant_<variant_code>`, e.g. `kidney_l__variant_horseshoe_kidney` | The base region_code resolves by stripping the suffix, like `__lod1`. |
| Templates | `packages/anatomy-assets/templates/<template_id>/body.glb` (and `svg/`), same mesh names in every template | `templates/` is an empty folder in the package today. Same names mean the viewer swaps the file, not the logic. |
| LOD | `<name>__lod1` as today, for glyphs and variants too | One loader rule. |

Required change for T172/T173 (does not work today): the existing test and `check_glb_regions.py` would reject `aux_` meshes and `__variant_` names. T172 must allow the `aux_` prefix and the `__variant_` suffix and add a check that every `variant_code` and `device_type` value has a glyph or mesh. New region codes (e.g. gallbladder is absent from the tree today) go through the Clinical Informaticist, not this spec.

## 6. Hazards

Existing: HZ-010 (resected organ drawn), HZ-001, HZ-002, HZ-003, HZ-009 (colour-only), HZ-011 (self-report styled as finding), HZ-022 (labels implying a grade). The hazard log is **not edited** here. The following are **proposed** for the CSO to accept, rename or reject:

| Proposed id | Hazard | Candidate controls (this spec) |
| --- | --- | --- |
| HZ-P1 | Variant or missing organ drawn as the template, so a finding appears on the wrong side or organ (situs inversus, single kidney) | Banner, default 2D for `situs_inversus`, side from the record only, ghost for a stated side, check list (3.2, 3.4) |
| HZ-P2 | Device glyph read as exact position, true size or working state | "per your record" label, marker not model, no function or model data, source link (3.3) |
| HZ-P3 | Scaled template or organ size read as the person's own size or a judgement of build | Group note only, clamp, no numbers, "illustrative" wording (3.1) |

## 7. Open points for review

- Child band edges and the clamp numbers are proposals (Clinical Informaticist, artist, CSO).
- Mapping `removed` (plan) to `resected` (this spec) needs T174 confirmation.
- A situs inversus mesh is deferred; v1.5 uses banner plus 2D.
- VI/EN strings need the Technical Writer and CSO pass (HZ-016). Not clinically reviewed; this file is a draft.

## 8. Contract reconciliation (S18-T178)

The merged code differs from the names above. The code is the contract; sections 1 to 7 are kept as written. Sources: `apps/api/src/medilens/modules/patient/domain/models.py` and `api/router.py` (#220), `apps/web/src/features/viewer/variants.ts` (#228), `packages/anatomy-assets` (#208). CSO questions on each gap: `safety/reviews/special-anatomy-kit.md`.

| Spec name | Code name | Difference |
| --- | --- | --- |
| `organ_status` values incl. `unknown` | `OrganStatus`: `present`, `resected`, `transplanted`, `absent_congenital`, `partial` | No `unknown`: an organ with no row is `present`. `organ_status_detail` / `side_not_stated` and `source_text` do not exist. |
| `status_date` (day/month/year) | `since_year` (1900-2100, nullable) on organ status and device items | Year only; the timeline does not swap ghost and organ by date yet. |
| `devices[].device_type` | `devices[].kind`: `implant`, `stent`, `pacemaker`, `icd`, `joint_replacement`, `dental_implant`, `other` | Viewer maps `pacemaker`, `icd` to glyph `pacemaker_icd`; `implant`, `other` to `other_implant`. No `plate_screw` kind (its glyph and copy are unused). No `laterality` or `source_ref` on the item. |
| `variants[].variant_code` | `variants[].code`: `situs_inversus`, `single_kidney`, `horseshoe_kidney`, `dextrocardia`, `other` (+ optional `note` ≤ 200 chars) | `dextrocardia` added (2D first like `situs_inversus`); `supernumerary_tooth` absent; `other_variant` is `other`. No side, so `single_kidney` ghosts nothing. |
| every item | `source`: `record` or `patient_reported` | Not in the spec; the viewer does not style `patient_reported` items apart yet. |
| `template_id` `adult_male`, `adult_female`, `child_0_4/5_11/12_17`, `adult_neutral` | viewer `TemplateId`: `male`, `female`, `child`, `default`; files `templates/{male,female,child}/body.glb`, `default` = `glb/body.glb` | One child band (age under 18). Not stored on the profile: derived in the viewer from sex and age, which the profile API does not send yet. |
| `scale` clamp 50-210 cm, 3-200 kg, factor 0.6-1.2 | `ratio = clamp(value / reference, 0.6, 1.2)` per axis; references in `variants.ts` `REF` | No cm/kg clamp; weight scales the whole model, organs included. Proposals. |
| Glyphs `glb/glyphs.glb`, `svg/glyphs.svg` | `glb/devices.glb` with `aux_device_<glyph>`; no SVG glyphs | 2D shows devices in the list only. |
| Variant mesh `<region_code>__variant_<code>` | naming accepted by `tests/assets/test_glb_regions.py`; no such mesh exists | Banner only for every variant. |
| `region_code` per item | any code in `region-tree.v1.yaml`, group nodes included | Viewer places nothing on a group node (list only). |
