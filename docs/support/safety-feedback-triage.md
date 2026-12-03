# Safety-feedback triage template (S15-T143)

Owner: medilens-support-success, with the medilens-clinical-safety-officer lens. Status: DRAFT for CSO review. Support model: [plan.md](plan.md). Macros: [macros.md](macros.md). Onboarding: [beta-onboarding.md](beta-onboarding.md).
Roles are placeholders: CSO `<cso-name>`, DPO `<dpo-name>`, security engineer `<security-name>`, QA `<qa-name>`, support lead `<support-lead>`. Never put PHI, record content or real names in a triage record.
Basis: BR-042; plan D137 (safety feedback goes to the CSO). Times are business hours unless stated.

## 1. Intake form (L1 fills; copy per report)

| Field | Content |
| --- | --- |
| Report id | `SF-<yyyymmdd>-<nn>` (assigned by L1) |
| Received (ICT) / channel | date-time, in-app form or email |
| App version / locale / trace id | from the form |
| What was shown | the text, colour or label the user saw, in the user's words (no record content) |
| What the user expected | one sentence |
| Region (`region_code`) and side | as displayed; "unknown" if the user cannot say |
| Record type | lab, imaging report, prescription, discharge summary, other (type only) |
| Screenshot | optional; synthetic or fully covered personal details. If it shows PHI: do not store it, ask for a covered one, note "PHI screenshot discarded" |
| Emergency signs in message? | yes / no. If yes, send macro M2 first |
| Medical-advice request? | yes / no. If yes, send macro M1 |
| Flags | `safety` / `privacy` / `security` |

## 2. Decision tree

1. Emergency signs in the message: send macro M2 now, then continue at step 2.
2. User asks what a result means for their health, dose, or what to do: send macro M1 (BR-042; do not interpret). If that is all, tag `safety`, log, and route to the CSO for awareness.
3. Does it say data of another person is visible, an account was accessed, or personal data leaked? Route to the security engineer (macro M8, IR plan) and DPO. Stop here; add the CSO only if harm to care is possible.
4. Is it about consent, access, export, delete or worry about how data is used? Route to the DPO (macros M4, M5).
5. Does it say the body region or side is wrong, the severity or colour is wrong or has no text label, the explanation text is misleading or alarming, or a finding written in the record is missing from the viewer? Route to the CSO (macro M3) and QA to reproduce.
6. Otherwise (layout, crash, upload, slow): product bug. Route to L2; no CSO action.

If unsure between a product bug and safety, treat as safety.

## 3. Routing and time limits

| Path | Named role | Acknowledge | Written conclusion |
| --- | --- | --- | --- |
| Wrong location or severity; misleading text; missed finding | CSO | Same business day (S2 at minimum) | Within 1 working day of receipt (CSO W6) |
| Security or privacy exposure | Security engineer (and DPO) | Immediately; 1 h, also out of hours | Per IR plan; DPO conclusion on its own timeline |
| Data-subject request | DPO | Placeholder 72 h, DPO to confirm | DPO timeline |
| Emergency or medical-advice message | Macro M2 / M1, CSO informed | Same day | CSO notes in the weekly review |
| Product bug | L2 on rotation (`<eng-rotation>`) | Per S-table | Per S-table |
| No acknowledgement within the limit | Support lead escalates to the CSO or DPO, then to the product manager | Next hour | n/a |

## 4. Severity and response times

| Level | Meaning for a safety report | First response | CSO conclusion |
| --- | --- | --- | --- |
| S1 | Plausible harm now: missed emergency routing, finding shown as normal when the record says otherwise, another person's data shown | 1 h | Same day; hot-fix considered |
| S2 | Wrong region, side or severity colour, or misleading text, on a real record flow | 4 h | 1 working day |
| S3 | Single-record mistake with a workaround (user can correct in Review), confusing but not misleading wording | 1 working day | 2 working days |
| S4 | Cosmetic wording or idea, no safety effect | 2 working days | Weekly review |

The CSO can raise a level; support never lowers one.

## 5. CSO conclusion (required before closing)

A `safety` ticket cannot be closed without all fields filled by the CSO (or the named deputy).

| Field | Content |
| --- | --- |
| Report id / severity (S1-S4) | |
| Classification | wrong data shown / misleading wording / missed emergency routing / privacy-related harm / no safety issue |
| Harm assessment | none / possible / likely, with one-line reason |
| Decision | hot-fix / content change / warning / no action |
| Hazard log delta | hazard id or "none" |
| Follow-up owner and due date | role and date |
| Reply approved for the user | macro id or approved text |
| CSO name and date | |

Reports are trended monthly by the CSO. Do not fabricate entries; a blank template row means no report exists.
