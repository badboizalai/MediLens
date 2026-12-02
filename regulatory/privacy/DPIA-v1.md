# DPIA v1 (đánh giá tác động xử lý dữ liệu cá nhân) — MediLens v1

> **DRAFT — legal review and DPO sign-off required (human).**
> Người soạn là một agent AI; không phải tư vấn pháp lý. Cập nhật từ [DPIA-v0.md](DPIA-v0.md) (giữ nguyên) bằng các kiểm soát đã xây đến 2026-12-02. Mọi chỗ không chắc chắn: `VERIFY:`. Phần không nêu lại (mô tả xử lý, căn cứ, luồng dữ liệu, quyền chủ thể) giữ như v0 trừ khi nêu dưới đây.

| Field | Value |
| --- | --- |
| Phiên bản / ngày | v1 / 2026-12-02 (thay thế v0 / 2026-10-23) |
| Liên kết | [data-inventory.md](data-inventory.md), [OTIA-decision.md](OTIA-decision.md), [../RDR-001.md](../RDR-001.md), [../legal/consent.md](../legal/consent.md), [../legal/privacy-notice.md](../legal/privacy-notice.md), [../legal/terms.md](../legal/terms.md), `docs/security/evidence-pack.md`, `docs/data/dsr-store-inventory.md` |
| Trạng thái dữ liệu | Chưa xử lý dữ liệu thật; chưa bắt đầu đếm 60 ngày nộp hồ sơ |

## 1. Thay đổi so với v0
- Đã soạn văn bản đồng ý tách theo mục đích, thông báo quyền riêng tư, điều khoản (VI + EN) trong `regulatory/legal/`.
- Đã xây: DSR (xuất, rút đồng ý, xóa), crypto-shredding trong PHI Service, tách PHI/AI Gateway, WAF/Security Hub/GuardDuty/Config (Terraform, chưa apply), Security Evidence Pack.
- Phát hiện khi đối chiếu mã: một số điều v0 coi là kiểm soát vẫn chưa nối với nhau (xem mục 4, 5).

## 2. Kiểm soát đã xây (bằng chứng trong repo)
| Rủi ro | Kiểm soát | Đường dẫn | Trạng thái |
| --- | --- | --- | --- |
| R1, R2 | Authz mặc định từ chối + ma trận route; RLS theo profile; admin không đọc PHI, break-glass 1 giờ có cảnh báo | `apps/api/tests/authz/test_route_matrix.py`, `apps/api/tests/db/test_rls_and_migration.py`, `apps/api/tests/admin/test_admin.py` | Có test |
| R1 | PHI Service là cổng duy nhất tới dữ liệu định danh; mã hóa phong bì AES-GCM, DEK theo profile; Clinical DB không có tên/email/SĐT | `apps/phi-service/src/medilens_phi/crypto.py`, `service.py`; `apps/api/tests/db/test_rls_and_migration.py` (test_no_phi_columns_in_clinical_schema) | Có test; KMS thật chưa apply |
| R1, R14 | Tách ECS PHI và AI Gateway; KMS CMK, S3 BPA, TLS (Terraform) | `infra/terraform/modules/ecs-service`, `storage`, `rds-postgres`, `network` | Chưa apply (chỉ một phần bằng chứng) |
| R2, R13 | Chia sẻ: phạm vi, hết hạn tối đa 168 giờ, thu hồi, chính sách Cedar, watermark | `apps/api/src/medilens/modules/sharing/policies/share.cedar`, `apps/api/tests/sharing/`, `apps/web/src/features/sharing/` | Có test |
| R3 | Redact PII trước LLM, fail closed; không PHI trong log (có test) | `apps/ai-gateway/src/medilens_ai_gateway/redaction.py`, `apps/ai-gateway/tests/test_gateway.py`, `apps/phi-service/tests/test_phi.py` (test_no_phi_in_logs) | Có test; recall chưa đo (O-06 evidence pack) |
| R4 | AI Gateway: allowlist mô hình, quota, cache theo tenant/profile | `apps/ai-gateway/src/medilens_ai_gateway/gateway.py`, `quota.py`, `cache.py` | Có test; DPA/điều khoản không huấn luyện chưa ký |
| R6 | Chống prompt injection: 50 ảnh độc, guardrails, cấp cứu → 115 | `tests/redteam/REPORT.md`, `apps/ai-gateway/src/medilens_ai_gateway/guardrails.py` | Có test/báo cáo |
| R7 | Người dùng xác nhận mọi trích xuất; `ai_value`/`user_value` tách; hiển thị độ tin cậy | `apps/api/src/medilens/modules/extraction/` | Có |
| R9 | DSR: xuất `GET /v1/me/export`; rút đồng ý `POST /v1/me/consents/{consent_type}/withdraw`; xóa `DELETE /v1/me` có `verify_erased`, rollback nếu còn sót, biên nhận idempotent | `apps/api/src/medilens/modules/identity/application/dsr_service.py`, `api/router.py`, `apps/api/migrations/versions/0010_dsr.py`, `apps/api/tests/dsr/test_dsr.py`, `docs/data/dsr-store-inventory.md` | Có test |
| R9 | Crypto-shredding theo profile (xóa DEK, trả 410 sau đó) | `apps/phi-service/src/medilens_phi/main.py` (`shred_profile`), `service.py`, `apps/phi-service/tests/test_phi.py` (test_crypto_shred_makes_data_unreadable) | Có test; **chưa được DSR của API gọi** (O-2) |
| R9 | Chặn xử lý khi rút đồng ý `health_data_processing` | `apps/api/src/medilens/modules/document/domain/models.py` (`ConsentWithdrawn`), `.../infra/sql_repository.py` | Có |
| R10 | Gold analytics giả danh, k ≥ 10 | `docs/data/metrics-mart.md` | Có thiết kế; xác minh giả danh có còn là dữ liệu cá nhân (O-5) |
| R11 | Hồ sơ trẻ em chỉ do người giám hộ (BR-001) | Mô hình `patient_profiles` | `VERIFY:` kiểm tra tuổi/consent giám hộ chưa thấy ở mức endpoint |
| R12 | Kế hoạch ứng phó 72 giờ | Chưa có (`docs/runbooks/` trống); xem mục 5 | **Chưa** |
| R14 | Dữ liệu tổng hợp, gitleaks CI; WAF/Security Hub/GuardDuty/Config | `.github/workflows/ci.yml`, `infra/terraform/modules/edge-security` | Một phần; SCP chặn snapshot chưa làm |

## 3. Đánh giá lại rủi ro (L x I; mức chủ quan của bản nháp, `VERIFY:` bởi DPO)
| ID | L | I | Score | Residual v1 | Ghi chú thay đổi so với v0 |
| --- | --- | --- | --- | --- | --- |
| R1 | 2 | 3 | 6 | Vừa | Mã đã có; hạ tầng thật chưa apply, bằng chứng AWS là human-only |
| R2 | 1 | 3 | 3 | Thấp | Ma trận authz + RLS có test |
| R3 | 2 | 3 | 6 | Vừa | Chưa đo recall redact ≥ 99%; chưa quét log toàn repo |
| R4 | 2 | 3 | 6 | Vừa | Vẫn chưa ký DPA; nhà cung cấp chưa chốt |
| R5 | 3 | 2 | 6 | Cao-vừa | OTIA chưa nộp; consent C2 mới là văn bản, chưa có mã ghi nhận/thực thi |
| R6 | 1 | 2 | 2 | Thấp | Đã kiểm thử |
| R7 | 2 | 3 | 6 | Vừa | Cần CSO duyệt nội dung |
| R8 | 2 | 2 | 4 | Thấp | Không đổi |
| R9 | 2 | 2 | 4 | Thấp-vừa | Backup hết hạn tối đa 35 ngày (RDS); crypto-shredding chưa nối DSR |
| R10 | 1 | 3 | 3 | Thấp | Không đổi |
| R11 | 1 | 3 | 3 | Thấp-vừa | Chưa thấy kiểm tra ở endpoint |
| R12 | 2 | 2 | 4 | Vừa | Chưa có IR plan (SEC-LG-04) |
| R13 | 1 | 3 | 3 | Thấp | Chia sẻ có hết hạn + watermark |
| R14 | 2 | 3 | 6 | Vừa | SCP snapshot chưa có |
| R15 (mới) | 2 | 3 | 6 | Vừa | Đồng ý theo mục đích C2-C4 chỉ có trên văn bản: không có endpoint ghi nhận đồng ý và không có thực thi cho C2-C4 → xử lý ngoài ý chí người dùng. Không dùng dữ liệu thật trước khi xây |
| R16 (mới) | 2 | 2 | 4 | Thấp-vừa | Rút đồng ý không xóa dữ liệu (chủ ý); người dùng có thể hiểu nhầm. Văn bản nêu rõ và dẫn tới `DELETE /v1/me` |

## 4. Đồng ý theo mục đích (BR-002) — hiện trạng
Văn bản tách 4 mục đích + email ([consent.md](../legal/consent.md)). Thực thi trong mã: chỉ `health_data_processing` chặn tải lên mới khi rút (tài khoản cũ không có bản ghi vẫn được phép, `VERIFY:` có chấp nhận được không). Endpoint rút nhận mọi `type` nhưng trả lỗi nếu chưa có bản ghi; chưa tìm thấy endpoint ghi nhận đồng ý và bản ghi đồng ý do client gửi (`terms_version`, `given_at`) trong `apps/api`.

## 5. Vi phạm và quyền chủ thể
- Thông báo vi phạm 72 giờ (Form 08, `VERIFY:`): ghi trong thông báo quyền riêng tư; kế hoạch ứng phó và diễn tập chưa làm (SEC-LG-04).
- Quyền: xuất, rút, xóa đã có endpoint; chỉnh sửa qua màn hình review; hạn chế/phản đối qua DPO bằng quy trình thủ công. Thời hạn trả lời `VERIFY:` theo NĐ 356/2025.
- Mâu thuẫn tài liệu: data-inventory D1 ghi "xóa cứng 30 ngày"; mã xóa ngay trong cùng yêu cầu (`dsr-store-inventory.md`). Cần chốt một chính sách.

## 6. Chuyển ra nước ngoài
Không đổi so với v0 và [OTIA-decision.md](OTIA-decision.md) (do người khác phụ trách; không sửa ở đây). Văn bản C2 và thông báo đã nêu nước/nhà cung cấp dạng `<placeholder>`; phải điền trước khi dùng.

## 7. Rủi ro còn lại và chấp nhận
Chưa chấp nhận. Còn rủi ro score ≥ 6: R1, R3, R4, R5, R7, R14, R15 (R9 hạ xuống 4). Điều kiện trước khi nhận dữ liệu thật: đóng O-1 đến O-4 và có chữ ký người thật.

| Người ký | Vai trò | Ngày | Quyết định |
| --- | --- | --- | --- |
| `<tên DPO>` | DPO | | Chờ |
| `<tên REG>` | REG | | Chờ |
| `<tên luật sư>` | Luật sư | | Chờ |

## 8. Việc mở
| ID | Việc | Chủ |
| --- | --- | --- |
| O-1 | Xây endpoint ghi nhận đồng ý theo mục đích và thực thi C2 (AI Gateway/chuyển nước ngoài), C3, C4; chốt tên `type` | backend, ai-gateway |
| O-2 | Nối DSR xóa với `shred_profile` của PHI Service và kiểm thử | backend |
| O-3 | Chốt nhà cung cấp LLM/OCR/email, ký DPA có điều khoản không huấn luyện | REG |
| O-4 | IR plan 72 giờ + diễn tập (SEC-LG-04), runbook trong `docs/runbooks/` | security |
| O-5 | Xác nhận dữ liệu giả danh/khử định danh có còn là dữ liệu cá nhân; chính sách khi rút C3 với bộ dữ liệu/mô hình đã phát hành | DPO, data-curator |
| O-6 | Chốt căn cứ pháp lý D4, D5, D8-D10 và thời hạn trả lời quyền chủ thể | luật sư |
| O-7 | Chốt chính sách xóa (ngay vs 30 ngày) và đồng bộ data-inventory | DPO |
| O-8 | Kiểm tra tuổi/consent giám hộ (BR-001) ở endpoint; hồ sơ cũ không có bản ghi đồng ý | backend |
| O-9 | Đo recall redact PII ≥ 99%; quét log toàn repo | ai-ml, security |
| O-10 | Nộp DPIA và OTIA trong 60 ngày kể từ ngày xử lý dữ liệu thật đầu tiên; `VERIFY:` cơ quan và mẫu | DPO |

## 9. Rà soát
Hằng năm hoặc khi đổi nhà cung cấp/mục đích/thêm CT (v2). Phiên bản kế tiếp (v2) khi đóng O-1 đến O-4.
