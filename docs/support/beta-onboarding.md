# Beta onboarding kit and feedback channel (S15-T143)

Owner: medilens-support-success. Status: DRAFT for CSO, DPO and QC review. Support model: [plan.md](plan.md). Macros: [macros.md](macros.md). Safety reports: [safety-feedback-triage.md](safety-feedback-triage.md).
All contacts, names, hours and links in `<...>` are placeholders the owner fills before launch. Synthetic data only; never put real contacts, PHI or record content here.
Basis: BR-042 (MediLens illustrates and explains your own record; it gives no diagnosis, dosing or prognosis). <!-- claims-ok -->

## 1. Welcome message

VI: Chào bạn, cảm ơn bạn đã tham gia bản thử nghiệm MediLens. MediLens giúp bạn xem và hiểu những gì đã được ghi trong hồ sơ của chính bạn, bằng hình minh họa cơ thể và lời giải thích dễ hiểu. MediLens không nhận định về tình trạng sức khỏe, không gợi ý thuốc hay điều trị. Mọi thắc mắc về sức khỏe, hãy hỏi bác sĩ của bạn; nếu khẩn cấp, gọi 115. Đây là bản thử nghiệm nên có thể còn lỗi; mọi góp ý của bạn đều giúp chúng tôi làm tốt hơn. Vui lòng chỉ dùng hồ sơ của chính bạn hoặc của người đã đồng ý, và che tên người khác khi chụp.

EN: Hello, and thank you for joining the MediLens beta. MediLens helps you view and understand what is written in your own records, with a body illustration and plain explanations. It does not assess your health, suggest medicines or suggest treatment. For any health question, ask your doctor; in an emergency, call 115. This is a beta, so things may be wrong, and your feedback helps us fix them. Please use only your own records, or records of someone who agreed, and cover other people's names when you take a photo.

## 2. First-session checklist

- [ ] Sign in and read the consent text; agree only if you are comfortable (health data needs explicit consent).
- [ ] Capture one record (section 3) and upload it.
- [ ] On the Review screen, compare each extracted item with the paper and correct anything that differs; confirm what is right.
- [ ] Open the body viewer; check that each colour comes with a text label and that the region matches the record.
- [ ] Find the in-app help form (section 4) and know where "Report a problem" is.
- [ ] Optional: try Share with a doctor and stop the share afterwards.

## 3. How to capture a record

Follow the [capture guide (EN)](../user-guide/capture-guide.en.md) / [hướng dẫn chụp (VI)](../user-guide/capture-guide.vi.md). In short: bright even light, page flat, phone straight above, all four corners in view, no flash on glossy paper, cover other people's names. Upload failed: macro M6 wording.

## 4. How to report a problem

Use the in-app help form (it pre-fills app version, locale and trace id). Tell us: what you did, what you expected, what you saw, and which screen. Choose the category: Bug, Wrong or confusing information, Privacy or security, Question or idea. Do not attach record photos or names; if you add a screenshot, cover personal details first. Do not send passwords or login codes. Backup if you cannot log in: `<SUPPORT_EMAIL>` (no medical documents by email). Emergency: call 115.

## 5. Feedback channel definition

| Item | Definition |
| --- | --- |
| Channel | In-app help form (default); `<SUPPORT_EMAIL>` backup; status page `<STATUS_PAGE_URL>` for incidents. Same channels as [plan.md section 2](plan.md). |
| Tags | Category: `bug`, `ux`, `extraction`, `viewer`, `idea`, `question`. Flags (taxonomy): `safety`, `privacy`, `security`. Context: `beta`, `locale-vi` or `locale-en`. A ticket may carry several flags. |
| Priority and SLA | S1 to S4 and first-response times exactly as [plan.md section 3](plan.md). Any flag raises the ticket to at least S2 until the owner role acknowledges it. |
| Who triages | L1 (`<support-lead>`'s queue) tags and routes within the first-response time; L2 reproduces bugs; L3 owner skill fixes via PR. Flagged tickets go to CSO, DPO or security engineer per [plan.md section 4](plan.md) and, for safety, [safety-feedback-triage.md](safety-feedback-triage.md). |
| Backlog | Product manager reviews tagged themes weekly (aggregates, no personal data). |
| Medical-advice requests | Reply with macro M1 (M2 first if emergency signs), tag `safety`, no interpretation. Wording is in [macros.md](macros.md); do not rewrite it. |

## 6. Open items

- Contacts, hours and links are placeholders until the owner fills them.
- CSO, DPO and QC have not reviewed this draft; macros wording in [macros.md](macros.md) is reused by reference only.
