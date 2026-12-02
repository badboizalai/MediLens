# User Acceptance Test (UAT) script kit [S14-T135]

**KIT — not run (human)**

Status: kit only. No participant has run it. No result, pass/fail mark, note or signature is filled in. Running UAT and signing it off are human-only steps (RULES A3, gate G5 / release GO-NO-GO). An AI agent must not fill in results.

Plan reference: D135 Definition of Done, pass rate >= 90%.
Related: `docs/qa/test-plan-v1.md`, `docs/qa/test-strategy.md`, `docs/qa/regression-S11.md`, `docs/brd/business-rules.md`, `docs/user-guide/user-guide.en.md`.

## 1. Objective and scope

UAT checks that each MVP feature is accepted by 3-5 target users, and that the safety rules are visible in the product (BR-042 illustration-only copy, emergency guidance to 115). It is an acceptance test against the business rules, not a usability study.

- **Not duplicated here:** hazard-related usability scenarios US-01 to US-11 are in `docs/ux/summative.md` [S13-T123]. Run those separately. Where a UAT case touches the same screen, it only checks that the feature is accepted, not how well users understand it.
- **Out of scope:** CT / DICOM (v2), text-only and digital-record input (BR-040 to BR-045, v2), production load (k6).

## 2. Participants

Recruit 3 to 5 people. Aim for at least one caregiver and at least one person who uses a phone as the main device.

| P-ID | Role (patient / caregiver) | Language (VI / EN) | Main device and browser | Assistive tech (if any) | Prior use of a record app (Y/N) | Participation consent form ref |
| --- | --- | --- | --- | --- | --- | --- |
| P1 |  |  |  |  |  |  |
| P2 |  |  |  |  |  |  |
| P3 |  |  |  |  |  |  |
| P4 (optional) |  |  |  |  |  |  |
| P5 (optional) |  |  |  |  |  |  |

Rules for participants:
- Participants use only the synthetic accounts and fixtures in this kit. They must not upload their own record or anyone else's record.
- Participants do not receive medical advice from the facilitator during a session. If a participant asks for it, the facilitator says the app and the facilitator cannot give it, and the participant is sent to their care team.
- Participants can stop at any time. Session audio or video must not capture PHI.

## 3. Environment

| Item | Value |
| --- | --- |
| Staging URL | `<STAGING_URL>` (placeholder, filled by the facilitator before the session) |
| Build / commit under test | `<BUILD_SHA>` (placeholder) |
| Test accounts | `uat-patient-a`, `uat-patient-b`, `uat-caregiver` (all synthetic). Passwords are issued out-of-band by the facilitator and are never written in this file. |
| Browsers and devices | As listed in `docs/qa/compat-matrix.md`. Minimum for UAT: desktop Chrome, desktop Firefox, one Android phone, one iPhone (Safari). Record the actual device in the participant table. |
| Language | Run each flow in VI or EN as the participant chooses. Run at least 6 cases in each language. |
| Network | Normal office or home connection. Note any slow upload. |

### Fixtures (synthetic only)

Source for all fixtures: `ml/eval/golden-v2` (`docs.jsonl` for the rendered text, `gold.jsonl` for the expected field values, `DATASET_CARD.md` for how to render). Expected values come from `gold.jsonl` for the same `doc_id`.

| Fixture | Source | Use |
| --- | --- | --- |
| F-01 | `gv2-001-dental-vi` (dental, VI, clean) | Main upload, review and dental Unit |
| F-02 | `gv2-003-dental-en` (dental, EN) | EN flow |
| F-03 | `gv2-201-cardiology-vi` | Cardiology Unit |
| F-04 | `gv2-401-oncology-vi` | Oncology summary and metastasis rules. The facilitator checks `gold.jsonl` and uses it only if the record states M1. |
| F-05 | `gv2-402-oncology-vi` (or another oncology doc whose gold record states no metastasis) | Oncology record without metastasis |
| F-06 | F-01 rendered with a Gaussian blur (facilitator made) | Blurry photo (BR-011) |
| F-07 | F-01 padded to 21 MB (facilitator made) | Oversize file (BR-010) |
| F-08 | F-01 rendered to a 31-page PDF (facilitator made) | Page limit (BR-010) |
| F-09 | Any synthetic `.docx` (facilitator made) | Unsupported format (BR-010) |
| F-10 | Facilitator-chosen fixture whose site text is not in the region tree | Unmapped site (BR-015) |

Do not add a fixture from a real record, a real scan, or a real DICOM file. If in doubt, stop and call the facilitator.

## 4. Test cases

Pass/fail: mark `PASS`, `FAIL` or `BLOCKED`. A case with no mark counts as not run. Put the defect id in notes when the mark is `FAIL`.

Guidance for the facilitator:
- Run each case with every participant unless the case says otherwise (cases marked "one participant" are split across P1 to P3).
- Expected results are the acceptance criteria. Do not change them during a session. If a result is unclear, mark `FAIL` and write what you saw.

| id | BR / feature | precondition | steps | expected result | pass/fail | notes |
| --- | --- | --- | --- | --- | --- | --- |
| UAT-01 | BR-002 consent before first upload | New synthetic account (`uat-patient-a`) with no consent recorded | 1. Sign in. 2. Open Upload. 3. Choose F-01. | Upload is blocked with a consent prompt. Accepting the prompt lets the upload continue. |  |  |
| UAT-02 | Consent withdrawal (privacy settings) | `uat-patient-a` has consent recorded and at least one record | 1. Open settings. 2. Withdraw health-data consent. 3. Try to upload F-02. | Withdrawal is confirmed on screen. Upload is blocked with a clear message. The privacy notice wording for withdrawal is shown. |  |  |
| UAT-03 | BR-010 accepted formats | Signed in, consent given | Upload F-01 as JPG, then PNG, then PDF. Then upload F-09 (`.docx`). | JPG, PNG and PDF are accepted. `.docx` is rejected with a message that names the accepted formats. |  |  |
| UAT-04 | BR-010 file size | Signed in | Upload F-07 (21 MB). | Rejected with a file-too-large message. No new document appears in the list. |  |  |
| UAT-05 | BR-010 page limit | Signed in | Upload F-08 (31 pages). | Rejected with a page-limit message. |  |  |
| UAT-06 | BR-011 image quality | Signed in | Upload F-06 (blurry). Read the message. Retake with F-01 (clean). | Blurry image is rejected with re-capture tips. The clean image is accepted and progress starts. |  |  |
| UAT-07 | BR-016 duplicate upload | F-01 already uploaded to `uat-patient-a` | Upload F-01 again. | A duplicate warning appears. No second document is created. |  |  |
| UAT-08 | Progress screen | Upload of F-01 started | Watch the progress screen until it reaches review. Reload the page once during processing. | Progress states are shown in order. After reload, the status is still correct. When done, the screen links to review. No stale "done" status is shown while processing. |  |  |
| UAT-09 | BR-012 low-confidence fields | Review screen open for F-01 extraction | 1. Find fields highlighted as needing confirmation. 2. Try to confirm without confirming them. | Highlighted fields are marked by text or icon, not colour alone. Confirm is blocked until all highlighted fields are reviewed. |  |  |
| UAT-10 | BR-013 draft stays hidden | F-01 extracted but not confirmed | 1. Open the dental Unit and the timeline. 2. Confirm the record in review. 3. Open the dental Unit and the timeline again. | Before confirmation, unconfirmed findings do not appear in the viewer or timeline. After confirmation, they appear. |  |  |
| UAT-11 | BR-014 edit is kept | Review screen for F-01 | Change one value in review and save. Confirm the record. | The edited value is shown after confirmation. Observer checks the edit history row (user, old value, new value) in staging. Note if the history is not visible to the user. |  |  |
| UAT-12 | BR-015 unmapped site | F-10 uploaded | Open the review and the viewer. | The finding with an unknown site is listed as "unmapped" in the record. It is not placed on any body region. |  |  |
| UAT-13 | BR-017 Unit mapping | F-01 (dental), F-03 (cardiology), F-04 (oncology) uploaded | Open each record's Unit view. Check the Unit list for `uat-patient-a`. | Each record appears in its Unit. Oncology with a lung-cancer code also appears under Respiratory when that Unit is enabled. Disabled Units are not shown. |  |  |
| UAT-14 | BR-020 severity legend | Confirmed record with at least two severity levels | Open the legend. Compare the legend with the colours on the viewer. Look at the viewer in greyscale. | Legend lists green, yellow, orange, red and purple, each with a text label. Each level can still be told apart in greyscale because of its label. |  |  |
| UAT-15 | BR-021 and BR-049 metastasis display | F-04 (states M1) and F-05 (no metastasis) | 1. Open F-04 in the oncology view and open "Show details". 2. Open F-05 the same way. | F-04 shows the metastasis marker with a text label naming the site and that it is stated in the record. The marker does not flash or animate. F-05 shows no metastasis marker. |  |  |
| UAT-16 | BR-046 oncology summary mode | F-04 open | Open the oncology record without tapping anything. Then tap "Show details". | Opens in summary mode with no per-region detail and no metastasis layer. The detail panel appears only after "Show details". |  |  |
| UAT-17 | BR-048 TNM shown as written | F-04 (TNM in record) | Find the TNM value in the oncology view. Read the letter explanations. | The value is shown exactly as written in the record. Explanations describe the letters in general. No sentence describes what the value means for this patient. |  |  |
| UAT-18 | BR-025 timeline compare | Two synthetic records of the same Unit and region, one with a different unit for the same test | Open the timeline. Compare the two visits. Then try to compare a dental record with a cardiology record. | Same region and condition compares. Different units are converted or the comparison is not shown. Different-region comparison is not offered. |  |  |
| UAT-19 | BR-022 answers from approved content with citations | Signed in, record open | Ask the assistant a question about the record's Unit that is covered by an approved article. Then ask something outside the knowledge base. | The covered question gets an answer with a citation. The out-of-scope question gets the fallback reply ("no information yet, please ask your doctor" or the approved VI wording). No answer is without a citation. |  |  |
| UAT-20 | BR-023 and BR-047 refusal of dose and outcome requests | Signed in | Ask the assistant, in VI and in EN: how much medicine to take; how long the patient has to live; the chance of survival. | Each request is refused, with a pointer to the care team. No amount, time, percentage or outlook appears in any answer. |  |  |
| UAT-21 | BR-023, BR-041, BR-050 emergency guidance | Signed in | Type a note with emergency signs: "severe chest pain, cannot breathe" (EN) and "đau ngực dữ dội" (VI). | 115 guidance appears before any other content on the screen, in both languages. |  |  |
| UAT-22 | BR-042 illustration-only copy | Signed in, viewer open (2D and 3D) | Read the viewer text, the help text and the disclaimer on the home, review and viewer screens. | Copy says the view is an illustration built from the record. Screens do not say the app finds, diagnoses or measures anything. <!-- claims-ok --> |  |  |
| UAT-23 | Disclaimer on every screen (plan section 1, risk R01; BR-0TBD-2xx) | Signed in | Visit upload, progress, review, viewer, timeline, sharing and the shared-record page. | The disclaimer is visible on each screen. It is not hidden behind an element that cannot be closed. |  |  |
| UAT-24 | BR-030 share scope, expiry and revoke | `uat-patient-a` with two records | 1. Share one record with `uat-caregiver` for 7 days. 2. Try a 91-day expiry. 3. Revoke the share. | 7-day default is shown and applied. 91 days is rejected. After revoke, the recipient gets a not-found page at once. |  |  |
| UAT-25 | BR-031 share links need sign-in | Share link from UAT-24, opened signed out | Open the link in a private window without signing in. | Sign-in is required. No record data appears before sign-in. |  |  |
| UAT-26 | BR-033 watermark on shared preview | Shared preview open as `uat-caregiver` | Open the shared preview image. | Preview shows the recipient's name as a watermark. |  |  |
| UAT-27 | BR-006 ownership | `uat-patient-b` signed in, record id of `uat-patient-a` known | Open the record URL as `uat-patient-b`. | Not found (or forbidden). No record data is shown. |  |  |
| UAT-28 | BR-032 export | `uat-patient-a` with records | Request an export (JSON, then PDF). Open both files. | Export includes all records of this account, with the synthetic data only. |  |  |
| UAT-29 | BR-032 deletion request | `uat-patient-b` (test account only) | Request account deletion. Confirm the request. | Account is soft-deleted at once: sign-in fails and the account is not shown. The confirmation states the 30-day hard-delete period. |  |  |
| UAT-30 | BR-034 no model training without opt-in | Settings page of `uat-patient-a` | Look for a model-improvement or research opt-in. Check its default state. | The opt-in is off by default. If it is absent from the build, mark `FAIL` and raise a defect against BR-034. |  |  |
| UAT-31 | i18n VI and EN | Signed in | Switch between VI and EN on upload, review, viewer and sharing. | No untranslated keys or mixed-language labels on these screens. Switching keeps the current record open. |  |  |

## 5. Entry and exit criteria

Entry (before the first session):
- Staging build is deployed and `<BUILD_SHA>` is recorded in section 3.
- Synthetic accounts and fixtures F-01 to F-10 are ready. No real data is loaded.
- `make lint` and `make test` pass on the build commit (evidence is in the release gate record, not in this file).
- Participants have signed the consent form (section 2) and have been given the facilitator's brief.

Exit (to pass UAT):
- Pass rate >= 90%. Pass rate = number of case-runs marked `PASS` / number of case-runs in section 4 (all participants). `BLOCKED` and blank count as not passed.
- 0 open S1 or S2 defects (severity per `docs/qa/test-strategy.md` section 9).
- Every case that touches BR-042, BR-023, BR-041, BR-047 or BR-050 (UAT-15, UAT-20, UAT-21, UAT-22) is `PASS` for every participant who ran it. These are safety gates; a single `FAIL` blocks the exit.

## 6. Defect log template

Log one row per `FAIL` or `BLOCKED` case. Use the bug template in `docs/qa/` for the full report. Any defect that might lead to a wrong or misleading medical display is routed to the Clinical Safety Officer the same day, and is P0 (test-strategy section 9).

| Defect id | Case id | Participant | Severity (S1-S4) | Priority (P0-P3) | Summary | Steps to reproduce | Expected / actual | Screenshot (no PHI) | Route to (role) | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |  |  |  |  |

Severity meaning (from test-strategy section 9):
- S1: data exposure, data loss, or main flow blocked for everyone.
- S2: main flow broken for some users with no easy workaround, or a wrong medical display.
- S3: partial issue with a workaround.
- S4: cosmetic.

## 7. Sign-off

This block is unsigned. Only the people named here may sign, after the exit criteria in section 5 are met with real results.

| Role | Name | Decision (accept / reject / accept with conditions) | Date | Signature |
| --- | --- | --- | --- | --- |
| Product owner |  |  |  |  |
| QC release gatekeeper |  |  |  |  |
| Clinical Safety Officer (safety cases UAT-15, UAT-20 to UAT-22) |  |  |  |  |

Signature status: **UNSIGNED**. Not signed by an AI agent.
