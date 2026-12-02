# Điều khoản sử dụng / Terms of Use

> **DRAFT — legal review and DPO sign-off required (human).** Bản nháp do agent AI soạn, không phải tư vấn pháp lý. Phiên bản `terms-v0.1-draft`. Nguồn: [intended-use](../intended-use.md), [forbidden-claims](../forbidden-claims.md), [RDR-001](../RDR-001.md). Điều khoản này **không** gộp các đồng ý xử lý dữ liệu; xem [consent.md](consent.md).

---
# TIẾNG VIỆT

**Nhà cung cấp:** `<tên pháp nhân/cá nhân vận hành>`, `<địa chỉ>`, `<email liên hệ>`.

## 1. MediLens là gì
MediLens giúp bạn xem lại và hiểu thông tin **đã được ghi sẵn** trong hồ sơ y tế của chính bạn, bằng hình minh họa cơ thể 2D/3D và nội dung giải thích mang tính giáo dục, có nguồn.

## 2. MediLens không làm gì (BR-042)
MediLens **không** đưa ra chẩn đoán, không đề xuất hay thay đổi điều trị hoặc thuốc, không đưa liều, không dự đoán diễn tiến hay thời gian sống, không phân tích hình ảnh để phát hiện hay đo tổn thương, không phân loại mức khẩn cấp và **không thay thế bác sĩ**. Hình minh họa chỉ mang tính tham khảo, không phải bản đồ vị trí chính xác. <!-- claims-ok -->

## 3. Cấp cứu
Nếu bạn hoặc người khác có dấu hiệu nguy hiểm, **gọi 115 ngay**. Không dùng MediLens trong tình huống cấp cứu.

## 4. Trách nhiệm của bạn
- Chỉ tải lên hồ sơ của chính bạn, hoặc của người bạn có quyền giám hộ/được ủy quyền hợp pháp; hồ sơ trẻ em chỉ do người giám hộ tạo.
- Xem lại và xác nhận các mục trích xuất tự động; bạn chịu trách nhiệm với nội dung bạn xác nhận hoặc tự nhập (gắn nhãn "người dùng tự khai").
- Hỏi bác sĩ về mọi quyết định y tế.

## 5. Chia sẻ
Bạn có thể chia sẻ chế độ chỉ xem với người bạn chọn, có phạm vi và hết hạn (tối đa 7 ngày mỗi lần, `MAX_EXPIRES_HOURS = 168`), thu hồi bất kỳ lúc nào (`DELETE /v1/shares/{share_id}`). Bạn chịu trách nhiệm chọn người nhận.

## 6. Dữ liệu và quyền riêng tư
Cách chúng tôi xử lý dữ liệu nằm ở [Thông báo quyền riêng tư](privacy-notice.md). Bạn có thể xuất dữ liệu, rút đồng ý và xóa tài khoản bất kỳ lúc nào.

## 7. Giới hạn trách nhiệm, thay đổi, luật áp dụng
`<giới hạn trách nhiệm, thay đổi điều khoản, luật áp dụng, giải quyết tranh chấp — luật sư soạn/duyệt>`. Khi điều khoản thay đổi đáng kể chúng tôi báo trước và lưu phiên bản bạn chấp nhận.

---
# ENGLISH

**Provider:** `<operating legal entity/person>`, `<address>`, `<contact email>`.

## 1. What MediLens is
MediLens helps you review and understand information **already written** in your own health records, using illustrative 2D/3D body models and sourced educational explanations.

## 2. What MediLens does not do (BR-042)
MediLens does **not** diagnose, recommend or change treatment or medication, give doses, predict outcomes or survival, analyse images to detect or measure lesions, triage urgency, or **replace your doctor**. Illustrations are for orientation only, not an exact location map. <!-- claims-ok -->

## 3. Emergencies
If you or someone else may be in danger, **call 115 now**. Do not use MediLens in an emergency.

## 4. Your responsibilities
- Upload only your own records, or those of someone you are legally entitled to manage; child profiles are created by guardians only.
- Review and confirm automatically extracted items; you are responsible for what you confirm or type (labelled "self-reported").
- Ask your doctor about any medical decision.

## 5. Sharing
You may share view-only access with people you choose, scoped and expiring (at most 7 days per share, `MAX_EXPIRES_HOURS = 168`), and revoke it at any time (`DELETE /v1/shares/{share_id}`). You are responsible for choosing recipients.

## 6. Data and privacy
How we handle data is in the [Privacy Notice](privacy-notice.md). You can export your data, withdraw consent and delete your account at any time.

## 7. Liability, changes, governing law
`<limitation of liability, changes to terms, governing law, dispute resolution — to be drafted/reviewed by a lawyer>`. We give notice of material changes and record the version you accept.
