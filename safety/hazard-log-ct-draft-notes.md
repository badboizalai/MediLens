# CT hazard log draft notes (S21-T208)

**DRAFT. Prepared by an AI agent. Every row in `hazard-log-ct-draft.csv` is `draft-pending-CSO`; nothing is approved and no sign-off is claimed. The Clinical Safety Officer (human) must review these rows before any CT feature is turned on.**

- Scale: `CRMP.md` sections 2 to 4. Columns match `hazard-log.csv`.
- Kept in a separate file on purpose: `hazard-log.csv` is not edited (its row count is pinned in a skill test, and HZ-025..027 plus CS-050..053 are reserved by open PR #235). Rows move into `hazard-log.csv` after the CSO decides.
- New ids: HZ-028..HZ-037. New controls: CS-054..CS-071. Reused: CS-002, CS-006, CS-017, CS-020, CS-025, CS-030, CS-031, CS-033, CS-035. CS-021 (illustration watermark) and CS-022 (placement error under 15 mm) come from the skill hazard catalog and were not used in the log before.
- Verify: `python3 .claude/skills/medilens-clinical-safety-officer/scripts/hazard_risk_check.py safety/hazard-log-ct-draft.csv --strict` gives 10 rows: 9 acceptable, 1 ALARP, 0 unacceptable, PASS. Residuals assume the planned controls are in place. Nothing for CT is on main yet, so today every row stays at its initial risk.

## Rows to tasks
| id | Hazard | Initial, then residual | Tasks that build or verify the controls |
| --- | --- | --- | --- |
| HZ-028 | CT view read as a radiology read or a diagnosis | 12 U, then 4 A | S21-T201 RDR-002 (#245), S21-T210 G0-R (CT), S22-T211 slice viewer, S22-T216 3D meshes |
| HZ-029 | Segmentation puts an organ in the wrong place or size, or draws a resected organ | 9 ALARP, then 6 ALARP | S22-T212 segmentation, S22-T214 label map, S22-T216 viewer, S22-T217 mesh quality |
| HZ-030 | Display implies a measurement (tumour size or volume) | 12 U, then 4 A | S22-T211, S22-T214, S22-T215 mesh/GLB, S22-T216 |
| HZ-031 | Left and right flipped by DICOM orientation | 9 ALARP, then 3 A | S21-T202 DICOM spike (#246), S21-T209 DICOM test set, S22-T211, S22-T216 |
| HZ-032 | Wrong series or another patient mixed into a ZIP | 9 ALARP, then 3 A | S21-T206a safe unzip (#258), S21-T206b upload API, S21-T209, S22-T211 |
| HZ-033 | Burned-in text or leftover identity shown | 9 ALARP, then 3 A | S21-T203 de-identification, S21-T205 threat model, S21-T209 |
| HZ-034 | Mesh from a different study date | 9 ALARP, then 3 A | S22-T215, S22-T216 (report linking is in S23) |
| HZ-035 | Window presets or colours suggest an abnormal finding | 9 ALARP, then 3 A | S22-T211 |
| HZ-036 | GPU fallback or stub output shown as real | 9 ALARP, then 3 A | S22-T212, S22-T213 GPU serving, S22-T216 |
| HZ-037 | Slow load leaves an old view on screen | 9 ALARP, then 3 A | S22-T216, S22-T217 |

S21-T204 (imaging storage ADR, #244) and S21-T207 (CT dataset licences) add no clinical hazard of their own. Their privacy and licence risks belong to security, regulatory and data-curator.

## What the CSO must decide
1. **Scores.** Accept or change the severity and likelihood of each row. The biggest questions are whether HZ-028 and HZ-030 are S4, and whether HZ-032 (another person's anatomy) should be S4.
2. **HZ-029 ALARP residual (6).** Segmentation QA only catches gross errors. Decide whether 6 ALARP is acceptable. If it is not, CT meshes must wait for clinician-checked QA thresholds, or only the template is shown.
3. **Watermark wording (CS-021), VI/EN.** Approve the text and where it appears. It counts only as information. The reduction for the S4 rows comes from CS-054..056.
4. **No measurement at all (CS-054, CS-058).** Confirm that a lesion is never drawn from the image, only placed as a region marker taken from the report, and that sizes are quoted word for word from the report.
5. **Preset names (CS-067, CS-068).** Approve the list of neutral window presets and their VI/EN names.
6. **Flag gate (CS-056).** Confirm the CT flag stays off until G0-R (CT) passes (S21-T210), RDR-002 is approved and these rows are signed.
7. **Where the rows go.** Once decided, move the rows into `hazard-log.csv` (and update the pinned row count in the skill test) or keep them as a CT annex.
