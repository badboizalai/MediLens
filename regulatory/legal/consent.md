# Văn bản đồng ý theo mục đích / Purpose-based consent texts

> **DRAFT — legal review and DPO sign-off required (human).** Bản nháp do agent AI soạn, không phải tư vấn pháp lý; chưa dùng cho dữ liệu thật. Mọi `<placeholder>` phải được người có thẩm quyền điền. Phiên bản văn bản: `consent-v0.1-draft`.
> Nguồn: `.claude/skills/medilens-regulatory-privacy-officer/assets/consent-texts-vi-en.md`, BR-002, BR-034, [data-inventory](../privacy/data-inventory.md), [DPIA v1](../privacy/DPIA-v1.md).

## Nguyên tắc / Principles
- Mỗi mục đích một ô đồng ý riêng, **không đánh dấu sẵn**, không gộp với Điều khoản sử dụng; từ chối mục đích tùy chọn không ảnh hưởng dịch vụ.
- Hệ thống lưu loại, phiên bản văn bản, thời điểm cho mỗi đồng ý (`identity.consents`: `type`, `terms_version`, `given_at`, `withdrawn_at`).
- Rút lại: `POST /v1/me/consents/{consent_type}/withdraw` (`apps/api/src/medilens/modules/identity/api/router.py`). Rút lại chỉ đặt `withdrawn_at` và dừng xử lý; **không tự xóa dữ liệu** (`docs/data/dsr-store-inventory.md`). Xóa dữ liệu: `DELETE /v1/me`.
- Trẻ em: chỉ người giám hộ tạo hồ sơ và đồng ý thay (BR-001).

## Trạng thái triển khai / Implementation status (đối chiếu mã, 2026-12-02)
| Mã (`type`) | Mục đích | Bắt buộc? | Rút lại qua endpoint | Hệ thống thực thi sau khi rút |
| --- | --- | --- | --- | --- |
| `health_data_processing` (C1) | Xử lý hồ sơ để cung cấp dịch vụ | Có, để dùng dịch vụ | Có | **Có**: chặn tải lên mới (`CONSENT_PROCESSING` trong `apps/api/src/medilens/modules/document/domain/models.py`; lỗi `ConsentWithdrawn`) |
| `ai_processing_overseas` (C2, tên đề xuất) | Xử lý bằng AI qua AI Gateway, gồm chuyển ra nước ngoài | Có, khi hạ tầng/nhà cung cấp ở nước ngoài | Endpoint chung nhận mọi `type` đã có bản ghi | **Chưa**: chưa có mã thực thi riêng (DPIA-v1 mục O-1) |
| `data_donation` (C3, tên đề xuất) | Tặng bản đã khử định danh để cải thiện mô hình | Không | Như trên | **Chưa**: chưa có pipeline quyên góp trong `apps/api`; không được dùng dữ liệu cho mục đích này cho đến khi có |
| `product_analytics` (C4, tên đề xuất) | Phân tích sử dụng sản phẩm giả danh | Không | Như trên | **Chưa** |

Chưa tìm thấy endpoint *ghi nhận* đồng ý (chỉ có xuất, rút, xóa) trong `apps/api`: màn hình đồng ý và endpoint ghi nhận là việc mở trước khi có dữ liệu thật.

---

# TIẾNG VIỆT

## C1 — Xử lý hồ sơ sức khỏe để cung cấp MediLens (cần để dùng dịch vụ)
"Tôi đồng ý để MediLens xử lý ảnh/tệp hồ sơ sức khỏe và thông tin tôi nhập (dữ liệu cá nhân nhạy cảm) nhằm trích xuất, hiển thị trên mô hình cơ thể minh họa và giải thích cho tôi. MediLens không đưa ra chẩn đoán hay lời khuyên điều trị." <!-- claims-ok -->
- **Rút lại:** Cài đặt > Quyền riêng tư, hoặc `POST /v1/me/consents/health_data_processing/withdraw`.
- **Hệ quả:** ngừng nhận tải lên mới. Dữ liệu đã có được giữ cho đến khi bạn xóa (`DELETE /v1/me`). Bạn vẫn xuất được dữ liệu (`GET /v1/me/export`).

## C2 — Xử lý bằng AI và ở nước ngoài (cần khi hạ tầng ở nước ngoài)
"Tôi hiểu và đồng ý rằng dữ liệu của tôi được lưu và xử lý trên hạ tầng đám mây tại `<vùng/quốc gia, hiện dự kiến Singapore>` và, sau khi che thông tin định danh, có thể được gửi qua AI Gateway của MediLens tới nhà cung cấp mô hình AI: `<danh sách nhà cung cấp, quốc gia>`. Các nhà cung cấp không được dùng dữ liệu này để huấn luyện mô hình của họ."
- **Rút lại:** như trên với `type` tương ứng. **Hệ quả:** MediLens ngừng gửi dữ liệu của bạn tới AI; trích xuất/giải thích tự động ngừng, bạn có thể nhập tay.

## C3 — Tặng bản đã khử định danh để cải thiện mô hình (tùy chọn)
"Tôi đồng ý đóng góp bản đã khử định danh của hồ sơ đã được tôi xác nhận để đánh giá và cải thiện mô hình của MediLens. Không đồng ý không ảnh hưởng đến việc dùng dịch vụ."
- **Rút lại:** như trên. **Hệ quả:** dữ liệu của bạn không được đưa vào các phiên bản bộ dữ liệu tạo sau thời điểm rút (DAT-10). Bản đã nằm trong bộ dữ liệu/mô hình đã phát hành: `<chính sách xóa — DPO quyết định>`.

## C4 — Phân tích sử dụng sản phẩm (tùy chọn)
"Tôi đồng ý để MediLens thu thập số liệu sử dụng đã giả danh (không chứa nội dung hồ sơ) để cải thiện sản phẩm."
- **Rút lại:** như trên. **Hệ quả:** ngừng thu thập số liệu mới; số liệu đã tổng hợp theo nhóm k ≥ 10 (DAT-09) không truy ngược được về cá nhân.

## C5 — Email sản phẩm (tùy chọn, nếu có)
"Tôi muốn nhận email về tính năng mới và mẹo sử dụng." Rút lại: liên kết hủy trong email hoặc Cài đặt.

---

# ENGLISH

## C1 — Process my health records to provide MediLens (needed to use the service)
"I agree that MediLens processes my health record images/files and the information I enter (sensitive personal data) to extract it, show it on illustrative body models and explain it to me. MediLens does not give a diagnosis or treatment advice." <!-- claims-ok -->
- **Withdraw:** Settings > Privacy, or `POST /v1/me/consents/health_data_processing/withdraw`.
- **Effect:** new uploads are blocked. Existing data is kept until you delete it (`DELETE /v1/me`). You can still export it (`GET /v1/me/export`).

## C2 — AI processing and processing outside Vietnam (needed while infrastructure is abroad)
"I understand and agree that my data is stored and processed on cloud infrastructure in `<region/country, currently planned: Singapore>` and, after identifying details are removed, may be sent through MediLens' AI Gateway to the AI model provider(s): `<provider list, country>`. Providers may not use this data to train their own models."
- **Withdraw:** as above with the matching `type`. **Effect:** MediLens stops sending your data to AI; automatic extraction/explanations stop and you can enter data by hand.

## C3 — Donate de-identified copies to improve models (optional)
"I agree to donate de-identified copies of records I have confirmed to evaluate and improve MediLens models. Saying no does not affect the service."
- **Withdraw:** as above. **Effect:** your data is not used in dataset versions created after withdrawal (DAT-10). Copies already inside released datasets/models: `<removal policy — DPO to decide>`.

## C4 — Product analytics (optional)
"I agree that MediLens collects pseudonymised usage metrics (no record content) to improve the product."
- **Withdraw:** as above. **Effect:** no new metrics collected; figures already aggregated in groups of at least 10 (DAT-09) cannot be traced back to you.

## C5 — Product emails (optional, if offered)
"I'd like to receive emails about new features and tips." Withdraw: unsubscribe link or Settings.
