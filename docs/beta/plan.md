# Closed beta plan (S15, weeks 29-30) - KIT

> **Status: PLAN ONLY. No participants recruited, no beta has run.** Owner: PO/PM. Needs: G2-CS signed, G3/G3-P passed, consent text signed off by DPO/legal. Metrics and stop rules: [success-criteria.md](success-criteria.md). Consent: [VI](../../regulatory/legal/beta-participant-consent.vi.md) / [EN](../../regulatory/legal/beta-participant-consent.en.md).

## 1. Scope
Closed beta of v1 (upload -> OCR + AI extraction -> user review -> 2D/3D viewer, dental/cardiology/oncology Units). MediLens illustrates and explains; it never diagnoses, doses or gives prognosis (BR-042). Goal: check that users finish the main flow, understand the result, and that nothing unsafe surfaces. <!-- claims-ok -->

## 2. Participants
- **Size:** 10-20 (target 15; stop recruiting at 20). Minimum 10 active to evaluate metrics.
- **Include:** adults 18+; reads Vietnamese or English; has or can bring a record (own, or a synthetic sample we supply); smartphone or laptop; signs consent.
- **Mix (aim, not quota):** >= 5 patients/caregivers with no medical background; >= 3 reading English records; >= 2 phone-only; >= 2 assistive-technology users; up to 3 clinicians/students for content feedback.
- **Exclude:** MediLens team and relatives; anyone under 18 (a child's record only via an adult guardian participant, BR-001); anyone who would use the app to decide treatment.
- **Source:** invitation through the owner's network; no paid ads, no scraping. Each participant gets a pseudonymous ID (`B-01`...); the name-to-ID list is held only by the owner, outside the repo.

## 3. Timeline
| Day | Activity | Owner |
| --- | --- | --- |
| D-7 to D-1 | Go/no-go check (section 6), recruit, send information + consent, support macros ready | PM, DPO, Support |
| D0 | Onboarding session (<= 20 min); consent recorded in-app before any upload | PM, Support |
| D1-D10 | Free use; 3 guided tasks (section 5); daily safety-report triage | Support, CSO |
| D7 | Mid-check: metrics snapshot, continue/pause decision | PM |
| D10-D14 | SUS + CSAT survey, 15-min interview each | PM, UX |
| D14 | Close: export/deletion offered to each participant, beta report | PM, DPO |

## 4. Environments and data rules
- **Environment:** `staging` with synthetic data only. Participants' own records go only to the environment that G3-P approves for real data (a `prod` tenant flagged `beta`, AppConfig flag). Never `dev` for participants.
- **Allowed data:** (a) synthetic records we supply, or (b) the participant's own records under a signed consent (health-data processing required; AI/overseas, analytics and donation are separate optional boxes, not pre-ticked).
- **Forbidden:** real data in dev/staging/CI, logs, tests, fixtures, screenshots or un-redacted prompts (RULES A5). Feedback and bug reports must not contain record content; use record IDs.
- **Withdrawal:** processing stops at once; deletion on request within the DSR SLA, verified with the DSR checklist.

## 5. Guided tasks
T1 upload a record and reach Review; T2 confirm or correct fields; T3 open the viewer and say which body region a finding relates to (unaided, timed).

## 6. Go / no-go to start (all required)
G2-CS and G3/G3-P evidence; consent text approved by DPO/legal; support channel and on-call owner named; rollback/flag-off tested; no open S1/S2 defects.

## 7. Roles
PM runs the beta; Support triages feedback; CSO triages safety reports within 24 h; DPO owns consent and withdrawals; SRE watches SLOs.

## 8. Open items (human)
Participant list and invitations; contact placeholders in consent; DPO/legal sign-off; survey tool (no PHI in it); real dates.
