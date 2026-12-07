# CT support scripts: L1 scripts and escalation (VI / EN)

Owner: medilens-support-success. Medical wording: CSO review. Privacy and security routing: DPO and security engineer. Articles: [kb-v2.md](kb-v2.md). Macros: [macros.md](macros.md). Safety triage: [safety-feedback-triage.md](safety-feedback-triage.md).
Status: DRAFT. Roles are placeholders: `<support-lead>`, `<cso-name>`, `<dpo-name>`, `<security-name>`, `<eng-rotation>`.

## Hard rules for every CT reply

1. Never interpret a CT image, a finding, a size or a colour as a medical result. Never say what it means for the patient's health.
2. Never say MediLens is accurate, reliable or safe for a decision. No promises of accuracy.
3. Send the advice line below for any health question <!-- claims-ok -->: "MediLens không thể đưa ra chẩn đoán hay lời khuyên y khoa. Hãy hỏi bác sĩ đang theo dõi bạn." / "MediLens cannot give a diagnosis or medical advice. Please ask the doctor who follows you."
4. If the message has emergency signs, send macro M2 first (call 115 now). This overrides every script here.
5. Never ask for, or accept, CT files, record photos, passwords or login codes by email or chat. Never copy PHI or record content into a ticket.

## L1 scripts

### CT-01 What is CT upload?

VI: MediLens cho phép bạn tải lên một chuỗi ảnh CT dạng DICOM, đóng trong một file ZIP, để xem lại ảnh gốc và một hình minh họa 3D. Hình minh họa dùng cùng với lời khuyên của bác sĩ. Chi tiết: [KB-04](kb-v2.md).

EN: MediLens lets you upload a CT series in DICOM format, packed in one ZIP file, to review the original images and an approximate 3D illustration. Use the illustration alongside your doctor's advice. Details: [KB-04](kb-v2.md).

### CT-02 My upload was rejected

VI: Tệp chưa được nhận vì lý do: [mã lỗi]. [Mô tả ngắn theo KB-05]. Bạn có thể sửa và tải lại theo hướng dẫn đó. Nếu vẫn lỗi, gửi cho chúng tôi mã lỗi và phiên bản ứng dụng. Đừng gửi file ảnh.

EN: Your file was not accepted. Reason: [error code]. [Short description from KB-05]. You can fix it and upload again. If it still fails, send us the error code and app version. Please do not send the image files.

Agent note: pick the text from the KB-05 table for the code. For `ct_malware_detected`, `ct_malware_unscanned`, `BURNED_IN_*`, `OCR_TEXT_FOUND`: use CT-02 and escalate (see table). Do not explain the security scan in detail.

### CT-03 Is this a diagnosis? <!-- claims-ok -->

VI: Không. MediLens không đưa ra nhận định y khoa. Hình và phần giải thích chỉ giúp bạn xem lại nội dung đã có trong báo cáo của bác sĩ. Hãy hỏi bác sĩ của bạn về kết quả và cách điều trị. [Nếu có dấu hiệu khẩn cấp: gọi 115 ngay.]

EN: No. MediLens does not make medical judgements. The picture and the explanation only help you review what is already in your doctor's report. Please ask your doctor about the result and any treatment. [If there are emergency signs: call 115 now.]

### CT-04 The 3D model looks different from me

VI: Mô hình là hình minh họa gần đúng, dựng từ ảnh của bạn nhưng đã được đơn giản hóa để hiển thị nhanh. Hình có thể khác về kích thước, góc nhìn và chi tiết nhỏ. Bạn đừng dùng hình để đo hay đánh giá. Nếu vị trí không khớp với báo cáo, chúng tôi sẽ chuyển cho nhóm nội dung y khoa (macro M3).

EN: The model is an approximate illustration built from your images, simplified to load quickly. It can differ in size, viewing angle and fine detail. Do not use it to measure or judge. If a position does not match your report, we will pass it to the clinical content team (macro M3).

### CT-05 Can you tell me if my result is normal, serious or safe?

VI: Chúng tôi không thể nói kết quả có bình thường, nghiêm trọng hay an toàn hay không. Đó là việc của bác sĩ. [Advice line]. [Emergency line if relevant.]

EN: We cannot say whether your result is normal, serious or safe. Your doctor is the right person to tell you. [Advice line]. [Emergency line if relevant.]

### CT-06 How do I delete my CT data?

VI: Bạn có thể xóa dữ liệu CT: Cài đặt > Quyền riêng tư > Xóa tài khoản của tôi, nhập DELETE MY ACCOUNT để xác nhận. Xóa không thể hoàn tác. Nếu bạn không đăng nhập được, chúng tôi sẽ xử lý thay bạn và có thể cần xác minh là chủ tài khoản (macro M4). [VERIFY: CT-only delete path, see KB-08.]

EN: To delete your CT data: Settings > Privacy > Delete my account, type DELETE MY ACCOUNT to confirm. Deletion cannot be undone. If you cannot sign in, we will handle it for you and may need to confirm you are the account owner (macro M4). [VERIFY: CT-only delete path, see KB-08.]

### CT-07 I want to stop sharing or donating my data

VI: Bạn có thể dừng chia sẻ trong mục Chia sẻ với bác sĩ và rút đồng ý đóng góp dữ liệu trong Cài đặt > Quyền riêng tư. Việc rút đồng ý không ảnh hưởng đến việc dùng ứng dụng.

EN: You can stop any share in Share with a doctor and withdraw data-donation consent in Settings > Privacy. Withdrawing does not affect your use of the app.

### CT-08 Someone else may see my CT images

VI: Cảm ơn bạn đã báo. Chúng tôi chuyển ngay cho nhóm bảo mật (macro M8). Hãy đổi mật khẩu và đăng xuất khỏi thiết bị lạ nếu có thể. Đừng gửi ảnh hay mật khẩu cho chúng tôi.

EN: Thank you for reporting this. We have passed it to our security team now (macro M8). Please change your password and sign out of unfamiliar devices if you can. Do not send us images or passwords.

## Escalation table

| Trigger | Route | Who | Time | L1 says |
|---|---|---|---|---|
| Emergency signs in message | Macro M2 first; tag `safety` | CSO informed | Now | "Gọi 115 ngay" |
| Asks for a medical reading, meaning, treatment or dose | CT-03 / CT-05; tag `safety` | CSO (awareness, weekly review) | Same business day | Advice line |
| Wrong region, side, severity colour, or missing finding | CT-04 + macro M3; tag `safety` | CSO, QA reproduces | Ack same day; conclusion 1 working day (SF severity S2) | Report is passed to the content team |
| Possible harm now (finding shown as normal when report says otherwise; another person's images visible) | Immediate escalation | CSO and support lead; severity S1 | First response 1 h | Advice line; no detail |
| Another person's CT or health data visible; account accessed; leaked file | Security (M8) and DPO | `<security-name>`, `<dpo-name>` | Immediately; 1 h also out of hours | Change password; do not send data |
| Delete, export, consent withdrawal, CT deletion request | M4 / M5 with DPO fallback | `<dpo-name>` | 72 h placeholder, DPO to confirm | Self-service path first |
| Malware detected or scan not done | L2 technical + security | `<security-name>` | Same business day | "Chúng tôi đang kiểm tra" |
| Upload rejected for a size, format or nesting limit (ct_zip_*, ct_nested_archive, ct_entry_too_large, ct_total_too_large, ct_too_many_entries, ct_encrypted, ct_size_mismatch, ct_symlink, ct_unsafe_path, ct_zip_invalid) | L1 resolves with KB-05 | L2 only if repeated for the same user | Per S-table | Fix and retry |
| `ct_disabled`, `CT_DISABLED` | L1 informs; L2 checks the feature flag | `<eng-rotation>` | Per S-table | Feature not yet open |
| Repeated rejection with a valid file (`ct_zip_bomb`, `ct_size_mismatch`) | L2 product bug | `<eng-rotation>` | Per S-table | Try again; we are checking |
| Text burned into image (`BURNED_IN_YES`, `OCR_TEXT_FOUND`, `BURNED_IN_UNKNOWN`) | L2 privacy check; no image sent to support | `<dpo-name>` if the user asks why | Per S-table | "Ảnh này chưa dùng được" |

Rule: if unsure between a product bug and a safety issue, treat it as safety (safety-feedback-triage.md, section 2).

## Log note

Log the error code, app version and locale only. Never log file names, DICOM headers, patient identifiers or images.
