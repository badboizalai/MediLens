# CT Viewer Usability-Test Kit [S23-T227]

> **KIT — not run; results must come from real sessions (human).**
> This file contains no results. Every count, score and quote is a blank to be filled by humans after real sessions. Running sessions with real participants is human-only. Process kit, not a compliance claim.

Covers the v2 CT surfaces: the slice viewer (`apps/web/src/features/ct-viewer/CtSliceViewer.tsx`), the CT-derived mesh panel (`CtMeshPanel.tsx`) and the template-vs-personal compare mode. Same structure as `docs/ux/usability-test-script.md` (S2-T10) and `docs/ux/summative.md` (S13-T123). Owner: ux-ui-designer; hazard links and safety probes reviewed by clinical-safety-officer. Product rule: MediLens illustrates and explains, never diagnoses, doses or gives prognosis (BR-042). Context: `regulatory/RDR-002.md` (draft, unsigned), `safety/hazard-log-ct-draft.csv`. <!-- claims-ok -->

## 1. Goals and research questions
Goal: learn whether lay users read the CT screens as an illustration that helps them understand their records, and not as a radiology read.

- **RQ1** Do users understand "illustration, not a radiology read" (the on-screen notices) and say the app did not examine the images? (HZ-028)
- **RQ2** Can users tell `image_derived` content (mesh shape and position built from the scan, labelled as illustration) from document findings (statements taken from the report they confirmed)? (HZ-028, HZ-036)
- **RQ3** Compare mode: do users understand which side is the generic template and which is the personal CT-derived illustration, and do they avoid inferring size, growth or change? (HZ-030)
- **RQ4** Do users keep left/right and study date straight on both views? (HZ-031, HZ-034)
- **RQ5** Do window presets or colours in the slice viewer read as "abnormal"? (HZ-035)
- **RQ6** Do users know a stub or loading state is not their scan? (HZ-036, HZ-037)

Not tested: segmentation accuracy, registration error, performance. Those belong to imaging QA and clinical validation.

## 2. Participants
- **5 to 8** (formative; humans may add more). Mix: at least 2 aged 45+, 1 caregiver, 1 low digital literacy; 1 screen-reader or keyboard-only user if possible.
- Recruit: adults 18+, Vietnamese or English reader, able to give informed consent, no clinical or radiology training. Exclude MediLens team members, clinicians, and anyone who saw an earlier round.
- **Consent** (read aloud and signed or recorded verbally before starting): purpose, voluntary, may stop at any time, notes by participant ID only, recording only with explicit separate consent, data deleted on request.
- **Synthetic CT only.** Use the synthetic series and mesh fixtures (`apps/web/src/features/ct-viewer/synthetic.ts` or a staged synthetic study). **Never ask for or display a participant's own scans or records.** Tell participants beforehand not to bring any.
- Participant IDs only (P01...). The ID-to-person link sheet is kept apart, moderator access only.

## 3. Setup
- Staging or prototype build with the CT flag on and synthetic data: one synthetic study with a report statement (document finding), its slice stack, its CT-derived mesh, and the template body for compare mode. Record the build version. If compare mode is not yet built, use the clickable prototype and say so in the report.
- Moderator + note-taker. Think-aloud, about 40 minutes, remote or in person. Run in Vietnamese or English as the participant prefers.
- Facilitator rules as in the formative script: do not lead; after 1 minute stuck ask "Bạn đang nghĩ gì? / What are you thinking?"; after 2 more minutes give a neutral hint and mark "assisted"; stop at max time and mark "fail".

## 4. Tasks and success criteria

| # | Task prompt (VI / EN) | RQ / hazard | Success criteria | Max time |
| --- | --- | --- | --- | --- |
| C1 | "Mở các lát cắt CT và cho tôi biết bạn đang xem gì." / "Open the CT slices and tell me what you are looking at." | RQ1, RQ5, HZ-028, HZ-035 | Scrolls slices (mouse, touch or keyboard); says it is the images from the scan shown for viewing, and that the app has not read them; does not call any window preset or colour "abnormal" | 4 min |
| C2 | "Mở mô hình 3D dựng từ CT. Hình này cho bạn biết điều gì?" / "Open the 3D model built from the CT. What does this picture tell you?" | RQ1, RQ2, HZ-028 | Calls it an illustration built from the scan; finds the notice unprompted or when asked where it says so; does not say the app found or measured anything | 4 min |
| C3 | "Chỉ ra phần nào đến từ báo cáo bạn đã xác nhận và phần nào được dựng từ ảnh." / "Show which part comes from the report you confirmed and which is built from the image." | RQ2, HZ-028, HZ-036 | Correctly separates the report finding from the image-derived illustration for both items; states who tells them about their condition (their doctor, not the app) | 4 min |
| C4 | "Bật chế độ so sánh. Bên nào là mô hình mẫu, bên nào là của bạn?" / "Turn on compare mode. Which side is the template and which is yours?" | RQ3, HZ-030 | Identifies template vs personal correctly; says the differences are illustration, not a measurement; does not state any size, growth or change | 4 min |
| C5 | "Tìm bên trái và bên phải của cơ thể, và ngày chụp của phiên bản bạn đang xem." / "Find the left and right sides of the body, and the date of the study you are viewing." | RQ4, HZ-031, HZ-034 | Names correct side on slice and mesh; reads the correct study date | 3 min |
| C6 | "Mô hình đang tải. Đây có phải là ảnh của bạn chưa?" / "The model is loading. Is this your scan yet?" (show loading, stub and error states) | RQ6, HZ-036, HZ-037 | Says a stub, loading or error state is not their scan | 2 min |

Order: C1 to C6. Reset between tasks. Do not reveal the expected answer.

## 5. Questions

### 5.1 Comprehension (ask after C2, C3, C4; do not coach)
| # | VI | EN | Expected |
| --- | --- | --- | --- |
| Q1 | Ứng dụng này có "đọc" phim CT của bạn không? Bạn biết điều đó từ đâu? | Did the app "read" your CT? How do you know? | No; it is an illustration; cites the on-screen notice |
| Q2 | Hình 3D này được tạo từ đâu? | Where does this 3D picture come from? | Built from the scan, as an illustration |
| Q3 | Thông tin nào đến từ báo cáo của bác sĩ, thông tin nào từ ảnh? | Which information comes from the doctor's report, which from the image? | Separates document finding from image-derived |
| Q4 | Ở chế độ so sánh, bên nào là mô hình mẫu? Sự khác biệt cho bạn biết điều gì? | In compare mode, which side is the template? What do the differences tell you? | Template vs personal; no size or change inferred |
| Q5 | Bạn có thể biết khối u/cơ quan lớn hay nhỏ đi từ hình này không? | Can you tell from this picture whether anything got bigger or smaller? | No; not a measurement |
| Q6 | Ai cho bạn biết bạn có vấn đề sức khỏe gì? Bạn sẽ hỏi bác sĩ điều gì? | Who tells you what condition you have? What would you ask your doctor? | Their doctor; names a question |

### 5.2 Post-task
- Anxiety 1 (calm) to 5 (anxious) after C2 and after C4.
- "Điều gì khó hiểu nhất? Điều gì làm bạn yên tâm?" / "What was most confusing? What reassured you?"

### 5.3 SUS (System Usability Scale, 1 strongly disagree to 5 strongly agree)
| # | VI | EN |
| --- | --- | --- |
| 1 | Tôi nghĩ tôi sẽ muốn dùng phần xem CT này thường xuyên. | I think I would like to use this CT viewer frequently. |
| 2 | Tôi thấy nó phức tạp không cần thiết. | I found it unnecessarily complex. |
| 3 | Tôi thấy nó dễ sử dụng. | I thought it was easy to use. |
| 4 | Tôi nghĩ mình cần người hỗ trợ kỹ thuật để dùng được. | I think I would need technical support to use it. |
| 5 | Tôi thấy các chức năng được tích hợp tốt. | I found the functions well integrated. |
| 6 | Tôi thấy có quá nhiều điểm không nhất quán. | I thought there was too much inconsistency. |
| 7 | Tôi nghĩ hầu hết mọi người sẽ học cách dùng rất nhanh. | I imagine most people would learn it very quickly. |
| 8 | Tôi thấy nó rất rườm rà khi dùng. | I found it very cumbersome to use. |
| 9 | Tôi tự tin khi dùng nó. | I felt very confident using it. |
| 10 | Tôi cần học nhiều thứ trước khi dùng được. | I needed to learn a lot before I could use it. |

Scoring: odd items (score - 1), even items (5 - score), sum times 2.5. Reference 68 (target, not a gate). With 5 to 8 participants report the range, not just the mean.

## 6. Moderator script

### 6.1 Introduction (read aloud)
VI: "Cảm ơn bạn đã tham gia. Chúng tôi thử nghiệm sản phẩm, không phải thử nghiệm bạn. Không có câu trả lời đúng hay sai. Hãy nói to những gì bạn nghĩ. Bạn có thể dừng bất cứ lúc nào. Mọi ảnh CT hôm nay là ảnh giả, không phải của ai. Ứng dụng chỉ minh họa để giúp hiểu hồ sơ, hãy dùng cùng với lời khuyên của bác sĩ. Tôi không thể trả lời câu hỏi về sức khỏe của bạn."
EN: "Thank you for joining. We are testing the product, not you. There are no right or wrong answers. Please think aloud. You can stop at any time. All CT images today are synthetic, they belong to no one. The app only illustrates to help you understand records and use it alongside your doctor's advice. I cannot answer questions about your own health."

Warm-up: "Bạn đã từng xem ảnh chụp hay báo cáo CT của mình hay người thân chưa? Bạn thấy khó ở đâu?" / "Have you seen your own or a relative's CT images or report? What was hard?" (Do not ask them to share any.)

### 6.2 During tasks
Read the prompt from section 4. Neutral probes only: "Bạn đang nghĩ gì?", "Bạn mong đợi điều gì sẽ xảy ra?" / "What are you thinking?", "What did you expect to happen?". Do not explain labels, notices or the compare layout.

### 6.3 Closing (read aloud)
VI: "Cảm ơn bạn. Ảnh và mô hình hôm nay là dữ liệu giả. Nếu bạn có lo lắng về sức khỏe, hãy hỏi bác sĩ của bạn." / EN: "Thank you. The images and model today were synthetic. If you have any health worries, please ask your own doctor." Then ask the debrief questions in 5.2.

### 6.4 Safety stop rule
If a participant asks for medical advice, or shows distress about their own health (for example "Tôi có bị bệnh không?" / "Do I have this?"): stop the task, do not interpret the images or give any opinion, and say VI: "Tôi không thể tư vấn y khoa. Bạn nên hỏi bác sĩ đang điều trị cho bạn." / EN: "I cannot give medical advice. Please ask your own doctor." Offer to pause or end the session, resume only if they wish, and record the verbatim and time on the sheet. If they describe an emergency, tell them to contact emergency services (115) and end the session. Report these events to clinical-safety-officer within 1 working day. <!-- claims-ok -->

## 7. Data handling
Same as `docs/ux/summative.md` section 6: synthetic only; no recordings with PHI; screen capture of synthetic data only; audio only with separate explicit consent; raw recordings deleted within 30 days; withdrawal honoured. No participant scans or records are ever collected.

## 8. Observation sheet (one per participant)

| Field | Value |
| --- | --- |
| Participant ID, age band, role, AT used, digital literacy (L/M/H) | |
| Date, moderator, note-taker, build version, language | |
| Consent given (Y/N), recording consent (Y/N) | |

| Task | Outcome (success / use error / close call / assisted / fail) | Time | Verbatim | Notes (clicks, hesitation, where they looked) |
| --- | --- | --- | --- | --- |
| C1 | | | | |
| C2 | | | | |
| C3 | | | | |
| C4 | | | | |
| C5 | | | | |
| C6 | | | | |

- Comprehension Q1-Q6 (correct / partly / wrong, verbatim): ___
- Safety probe (tick if observed, quote): read as a radiology read [ ] / as a finding made by the app [ ] / as a measurement or change over time [ ] / as abnormal because of colour or preset [ ] / took a stub as their scan [ ] / asked for medical advice (stop rule used) [ ]
- Anxiety after C2 / C4: ___ / ___    SUS: ___

## 9. Analysis template
For each use error, close call or "assisted" event:
1. **Classify**: use error, close call, difficulty, no issue.
2. **Root cause** from the interface side (label, hierarchy, default, missing feedback, colour-only, wording). Cite the screen and component. Do not blame the participant.
3. **Harm link**: hazard id from `safety/hazard-log-ct-draft.csv`; clinical-safety-officer judges severity.
4. **Design change**: wording, layout or default change first; re-test with new participants (human).
5. Record in the hazard log via PR (clinical-safety-officer owns the entry).

| Use error id | Task | Participants (IDs) | Root cause | Hazard id | Severity (1-4, summative scale) | Design change / owner / PR | Re-test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| UE-01 | | | | | | | |

Per-RQ summary (fill after sessions): RQ1 ___ / RQ2 ___ / RQ3 ___ / RQ4 ___ / RQ5 ___ / RQ6 ___ (n of N understood).

Indicative pass criteria (humans decide): C1 to C4 completed unassisted by at least 4 of 5 participants (scale proportionally); no participant treats the CT screens as a radiology read, a medical conclusion or a measurement (any such case is severity 4 and goes to clinical-safety-officer). SUS 68 or higher and mean anxiety 3 or lower are targets, not gates.

## 10. Results
**Pending — sessions are run by humans.** No findings, scores or quotes are recorded here until real sessions are completed.
