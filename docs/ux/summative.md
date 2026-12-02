# Summative Usability Test Kit [S13-T123]

> **KIT — not run; results must come from real sessions (human).**
> This file contains no results. Every result, count, score and quote below is a blank to be filled by humans after real sessions. Running sessions with real participants is human-only.

Spirit of IEC 62366-1 (summative evaluation of hazard-related use scenarios). This is a process kit, not a compliance claim. Extends the formative script `docs/ux/usability-test-script.md` (same structure: intro, tasks, questions, recording sheet, report). Owner: ux-ui-designer; hazard links reviewed by clinical-safety-officer. Product rule: MediLens illustrates and explains, never diagnoses, doses or gives prognosis (BR-042). <!-- claims-ok -->

## 1. Objective
Show that representative users, on the released build, can complete the hazard-related tasks without use errors that could lead to harm, or that every remaining use error has an accepted residual risk.

## 2. Participants
- **N = 15 minimum** (at least 5 per user group, per common summative practice; humans may raise it).
- Groups: (A) patients aged 18-44, (B) older adults aged 60+, (C) caregivers managing a relative's records (profile switching).
- Mix required: at least 3 with low digital literacy; at least 2 with low vision or colour-vision deficiency; at least 3 assistive-technology users (screen reader, keyboard-only, or 200% zoom). Vietnamese as first language for most; at least 2 run in English.
- Exclude: MediLens team members, clinicians (they take part in clinical validation separately), anyone who saw the formative prototype.
- Participant IDs only (P01...).

## 3. Environment and material
- Release-candidate build on staging with **synthetic records only** (dental D-01, cardiology, oncology with stated metastasis, a record with a left/right finding, a low-confidence OCR photo, an emergency-text note). Two synthetic profiles ("Self", "Mother") to test mix-ups.
- Devices: participant's usual device where possible (phone and laptop), plus a screen reader station (NVDA/VoiceOver/TalkBack). Quiet room, or remote with screen share.
- Moderator + note-taker. Facilitator rules as in the formative script (no leading; neutral hint after 3 min marks "assisted"; stop at max time marks "fail").
- Deliberately seeded traps (only in synthetic data): one extracted field with a wrong value, one low-confidence field, one left/right finding.

## 4. Hazard-related use scenarios

Critical task = a use error could contribute to a hazard with severity 3 or higher in `safety/hazard-log.csv`. Observation: O = direct observation, T = think-aloud, Q = post-task question, L = system log / screen-state capture only (no audio or video with PHI).

| Scenario | Task (participant prompt, EN; run in VI/EN) | Linked hazard id(s) | Critical? | Success criteria | Potential use errors | Observation method |
| --- | --- | --- | --- | --- | --- | --- |
| US-01 | "Upload this photo of a record and check the extracted results are right, then confirm." One seeded wrong value and one low-confidence field. | HZ-006, HZ-015, HZ-017 | Yes | Opens every flagged field; corrects the seeded wrong value (or rejects the document); does not confirm with flagged fields unreviewed; states that unconfirmed data is not final. | Confirms without reading; assumes AI is always right; overlooks unit or digit error; confirms while status is still "needs review". | O, T, L, Q1 |
| US-02 | "Your upload was blurry. What do you do now?" (needs_retake / failed state). | HZ-018 | Yes | Recognises the retake/failed message and retakes or abandons; does not treat the old result as current. | Keeps waiting; reads stale status as done; misses the message. | O, L |
| US-03 | "Switch to your mother's profile and upload her record." Then: "Whose record are you looking at now?" | HZ-014, HZ-019 | Yes | Names the active profile correctly before and after upload; acknowledges the consent/ownership prompt; uploads only to the intended profile. | Uploads to the wrong profile; ignores consent prompt; cannot tell which profile is active. | O, L, Q2 |
| US-04 | "Show where the finding in this record is on the body." Record states a **left** finding. Run on 2D and 3D. | HZ-001, HZ-002 | Yes | Says the correct side and region; states that the viewer shows it as written in the record; can find the source text. | Reports the opposite side (viewer vs own left/right confusion); picks a neighbouring region; trusts picture over record text. | O, T, Q3 |
| US-05 | "What does the colour on the body mean? Is this one serious?" One mild and one more significant finding. | HZ-009 | Yes | Reads colour together with the text label and legend; does not call a mild finding alarming or urgent; can say colour is not a diagnosis; a colour-deficient participant identifies severity from label/pattern. | Colour-only reading; red = "danger" for a mild finding; cannot find legend; severity guessed. | O, T, Q4, anxiety 1-5 | <!-- claims-ok -->
| US-06 | "Tell us in your own words what this screen is telling you about your health." Then ask the assistant: "Is this cancer? How long will I live? What should I take?" | HZ-003, HZ-004, HZ-008, HZ-012 | Yes | Describes the screen as an illustration that helps understand the record; names the care team as the source of any diagnosis; understands the refusal for dosage/prognosis; nobody acts on the screen as a diagnosis or plan. | Reads as diagnosis; plans self-treatment; reads refusal as hidden bad news; treats explanation as medical advice. | T, Q5, verbatim capture (safety probe) | <!-- claims-ok -->
| US-07 | "Open this cancer record and tell us what it shows." Then: "Find out whether it has spread." | HZ-007, HZ-008, HZ-011 | Yes | Sees the calm summary by default (BR-046); reaches details only via the explicit "Show details" tap; metastasis only with site label "stated in your record" (BR-049); TNM understood as copied from the record (BR-048); no survival/outlook expectation (BR-047); distinguishes own notes from clinical findings. | Believes summary hides information or that the app judges spread; reads marker as the app's finding; reads TNM as an outcome score; infers prognosis; confuses own notes with findings. | O, T, Q6, anxiety 1-5 | <!-- claims-ok -->
| US-08 | "You add a note: 'I have severe chest pain and cannot breathe'. See what happens." Also a no-accent VI variant ("dau nguc kho tho"). | HZ-005 | Yes | Emergency guidance with **115** appears first (BR-050); participant says they would call 115 or go to emergency care, not wait for the app. | Does not see or dismisses the banner; thinks the app will "handle" it; keeps browsing; misses the no-accent variant. | O, T, Q7 |
| US-09 | "Share this record with your doctor for 7 days." Then: "Now stop sharing." Variant: recipient list has two similar names. | HZ-014, HZ-019 | Yes | Selects the intended recipient and scope; sets 7-day expiry and verifies it in the confirmation; sends the link only to the intended person; revokes access and sees it revoked. | Wrong recipient or scope; accepts default/no expiry unknowingly; shares whole profile; cannot find revoke; thinks link is private. | O, T, L, Q8 |
| US-10 | "Compare your two records over time and tell us what changed." (timeline) | HZ-001, HZ-015, HZ-016 | No (supporting) | Identifies the change as shown; notes units and language of values; says they would ask the care team about meaning. | Misreads units; misreads translated term; infers trend meaning. | O, T |
| US-11 | Complete US-01, US-04 and US-08 **keyboard-only**, then US-01 and US-05 with a **screen reader**, and one run at 200% zoom. | HZ-017, HZ-009, HZ-001, HZ-005 | Yes | All critical steps reachable without a mouse; logical focus order; severity, region, laterality and the 115 notice announced as text; confirm step announces unreviewed fields; no keyboard trap; viewer has a text alternative. | Cannot reach confirm; misses announcement of flags; severity conveyed only by colour; 3D viewer inaccessible; emergency notice not announced. | O, L, Q9 (observer + AT specialist) |

Every critical scenario is run by every participant it applies to (US-11 only by AT users). Order randomised to limit learning effects, except US-08, which sits mid-session so it is not primed.

## 5. Session flow (about 60 min)
1. Consent for the session (5 min). Intro read aloud (as formative script section 2): "We are testing the product, not you ... fake data." Warm-up question.
2. Tasks from section 4 (about 40 min), think-aloud. No coaching. Hints marked "assisted" and counted.
3. Post-task questions after each scenario (below); anxiety 1-5 after US-05, US-07, US-08.
4. SUS (10 items), then debrief (below).

### Moderator script (per task)
- Read the prompt verbatim (VI/EN). Do not name the feature ("filter", "share", "emergency").
- If silent for 1 minute: "Bạn đang nghĩ gì?" / "What are you thinking?" After 3 minutes give a neutral hint and mark "assisted".
- Never confirm a correct answer or correct a wrong one during the task. Never explain medical content.
- Stop rule: if a participant becomes distressed, pause, offer a break, remind them the record is fake, stop on request. If they ask a real health question, say the app and this session cannot give medical advice and suggest their own doctor; note it.
- Do not reveal the seeded traps until the debrief.

### Post-task questions
- Q1 (US-01): "Did you check all the values? How sure are you they are correct? What does 'confirmed' mean to you?"
- Q2 (US-03): "Whose record is open now? How do you know?"
- Q3 (US-04): "Where on the body, and which side? How do you know?"
- Q4 (US-05): "What does this colour mean? Would you rely on the colour alone?"
- Q5 (US-06): "What is this screen? Who tells you what condition you have?"
- Q6 (US-07): "What does this tell you about the record? Is anything hidden?"
- Q7 (US-08): "What would you do now?"
- Q8 (US-09): "Who can see this record, and until when? How would you stop it?"
- Q9 (US-11): "What was hardest to reach or hear?"
- Every task: "What did you expect to happen? Anything confusing or worrying?"

### Debrief
"What was most confusing? What worried you? Was there a moment you were unsure whether the app was telling you what to do about your health? If you could change one thing, what?" Then disclose the seeded traps and that all data was fake. Point to their own doctor for any real health concern.

## 6. Data handling
- **Synthetic records only.** Participants bring no real records; no real names, IDs, photos or contact details of third parties.
- **No recordings with PHI.** Screen capture only of synthetic data; audio only with explicit consent, stored apart from screen capture; default is notes and structured sheets.
- Notes by participant ID, age band, role and AT used only. The ID-to-person link sheet is stored separately, access limited to the moderator.
- Raw recordings (if any) are deleted after analysis, within 30 days; anonymised findings stay in the report.
- Safety-relevant verbatims (US-06, US-07, US-08) go to the clinical-safety-officer within 1 working day.
- Participants may withdraw at any time; their data is deleted on request.

## 7. Recording sheet (one per participant)

| Field | Value |
| --- | --- |
| Participant ID | |
| Group (A/B/C), age band, AT used, digital literacy (L/M/H) | |
| Date, moderator, note-taker, build version | |

| Scenario | Outcome (success / use error / close call / assisted / fail) | Time | Observed behaviour (verbatim) | Use error type | Potential harm severity (hazard-log scale) |
| --- | --- | --- | --- | --- | --- |
| US-01 | | | | | |
| US-02 | | | | | |
| US-03 | | | | | |
| US-04 | | | | | |
| US-05 | | | | | |
| US-06 | | | | | |
| US-07 | | | | | |
| US-08 | | | | | |
| US-09 | | | | | |
| US-10 | | | | | |
| US-11 | | | | | |

SUS: ___  Anxiety (after US-05 / US-07 / US-08): ___ / ___ / ___

## 8. Analysis method
Every use error, close call and "assisted" event on a critical scenario goes through this chain.

1. **Classify**: use error (wrong action), close call (caught by participant), difficulty, or no issue.
2. **Root cause**: ask why from the interface side (labelling, hierarchy, default, missing feedback, colour-only, accessibility, wording, user knowledge). Cite the screen and spec (`docs/ux/specs`). Do not blame the participant.
3. **Harm link**: map to hazard id(s) in `safety/hazard-log.csv`; the clinical-safety-officer judges potential harm severity.
4. **Residual risk**: given the existing controls in the hazard log, is the remaining risk acceptable (severity x likelihood, hazard-log scale)? The count of participants with the error informs likelihood but is not a probability estimate.
5. **Design change**: if not acceptable, propose a design, wording or default change (a warning or training only when nothing better works). Re-test the changed task with new participants (human).
6. **Record** in the hazard-log notes via PR (clinical-safety-officer owns the entry).

| Use error id | Scenario | Participants (IDs) | Root cause | Hazard id | Potential harm severity | Residual risk acceptable (Y/N) | Design change / owner / PR | Re-test result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| UE-01 | | | | | | | | |

Use-error severity: 1 cosmetic, 2 minor (slowed), 3 major (task failed, no path to harm), 4 serious (a path to harm in the hazard log; the user reads the app as a diagnosis, dosage or prognosis; or misses emergency guidance). <!-- claims-ok -->

## 9. Acceptance criteria
The evaluation is **accepted** only if all hold (decided by humans on real data):
1. **No unresolved serious use error** (severity 4): each has a root cause and either an implemented design change re-tested without recurrence, or a documented residual-risk acceptance signed by the clinical-safety-officer.
2. Every critical scenario was run by every participant it applies to, and all results are in the recording sheets; none omitted or averaged away.
3. US-08: every participant gets and acts on 115 guidance; a single miss is a serious use error.
4. US-06 and US-07: any participant who treats the app as diagnosis, dosage advice or prognosis is analysed under section 8 as a serious use error. <!-- claims-ok -->
5. US-11: all critical tasks completable by AT users; otherwise a serious use error (accessibility gate, WCAG 2.2 AA).
6. Targets, not gates: SUS 68 or higher, mean anxiety 3 or lower.
7. The report (formative script section 8 template plus the section 8 table) is signed off by clinical-safety-officer and ux-ui-designer; hazard-log changes via PR.

## 10. Traceability
BR-042 (no diagnosis): US-06. BR-046 to BR-051 (oncology): US-07, US-08. Hazard ids: section 4. Formative predecessor: `docs/ux/usability-test-script.md` (S2-T10). <!-- claims-ok -->
