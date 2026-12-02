# OTIA: hồ sơ đánh giá tác động chuyển dữ liệu cá nhân ra nước ngoài (bản nháp)

> **DRAFT — DPO/legal review and filing are human actions.**
> Bản nháp giáo dục, không phải tư vấn pháp lý. Người soạn là một agent AI. Hồ sơ này **chưa được nộp, chưa được duyệt**. Chi tiết chưa chắc chắn được đánh dấu `VERIFY:` (số mẫu, cơ quan tiếp nhận, định nghĩa "chuyển" theo Luật 91/2025/QH15 và NĐ 356/2025).

| Field | Value |
| --- | --- |
| Task | S13-T125 |
| Phiên bản / ngày soạn | v0 / 2026-12-02 |
| Liên kết | [OTIA-decision.md](OTIA-decision.md), [DPIA-v0.md](DPIA-v0.md), [data-inventory.md](data-inventory.md), [ADR-012](../../docs/architecture/adr/0004-region-and-bedrock.md) |
| Mẫu | Form 09 (`VERIFY:` số mẫu hiện hành) |

## 1. Quyết định và căn cứ

**Quyết định (đề xuất, chờ DPO/REG ký): OTIA là bắt buộc.** Hồ sơ phải được người thật nộp trong vòng **60 ngày** kể từ ngày bắt đầu xử lý dữ liệu thật; cập nhật khi đổi nhà nhận, vùng hoặc mục đích.

Căn cứ:
1. Dữ liệu C4/C3 (D1-D4, D6, D12) được lưu và xử lý tại AWS ap-southeast-1 (Singapore), ngoài Việt Nam (ADR-012; `infra/terraform/envs/staging/network.tf`).
2. Văn bản đã redact (D7) được gửi tới mô hình qua Bedrock; vùng/cross-region inference chưa chốt (`VERIFY:`).
3. Chưa có cơ sở loại trừ: dữ liệu mã hóa hoặc đã redact vẫn được coi là có thể thuộc phạm vi cho tới khi luật sư xác nhận (`VERIFY:`). Cách thận trọng: coi là **có** chuyển.

Tình trạng: dev/staging chỉ dùng dữ liệu tổng hợp (D13), chưa bắt đầu đếm 60 ngày. Ngày bắt đầu xử lý dữ liệu thật: `____`. Hạn nộp: ngày đó + 60 ngày: `____`.

## 2. Bên chuyển và bên nhận (placeholder)

| Vai trò | Pháp nhân | Quốc gia | Liên hệ | Ghi chú |
| --- | --- | --- | --- | --- |
| Bên chuyển (controller) | `<TÊN PHÁP NHÂN/CÁ NHÂN VẬN HÀNH>` | Việt Nam | `<DPO: tên, email>` | `VERIFY:` |
| Bên nhận: hạ tầng | Amazon Web Services `<pháp nhân ký DPA>` | Singapore (ap-southeast-1) | `<liên hệ DPA>` | DPA chưa ký |
| Bên nhận: LLM | AWS Bedrock (dự kiến) `<nhà cung cấp mô hình>` | `<vùng; VERIFY:>` | `<liên hệ>` | Cần điều khoản không huấn luyện |
| Bên nhận: OCR cloud (tùy chọn) | `<chưa chọn>` | `<VERIFY:>` | | Mặc định OCR cục bộ |
| Bên nhận: email, IdP | `<SES/Resend; Cognito/Keycloak>` | `<VERIFY:>` | | Chỉ D4 |

## 3. Mục đích chuyển (tách riêng)

| # | Mục đích | Bên nhận |
| --- | --- | --- |
| P1 | Lưu trữ và vận hành dịch vụ (upload, DB, backup) | AWS Singapore |
| P2 | Trích xuất có cấu trúc từ văn bản đã redact | Bedrock |
| P3 | Giải thích minh họa có trích dẫn (chỉ minh họa, theo BR-042) | Bedrock |
| P4 | Xác thực và email thông báo | IdP, nhà cung cấp email |
| P5 | Đánh giá/cải tiến mô hình (chỉ khi người dùng opt-in riêng, BR-034) | AWS `ml-*`; không gửi bên thứ ba |

## 4. Loại dữ liệu, khối lượng

| Dữ liệu (data-inventory.md) | Nhạy cảm | Mục đích | Ước tính khối lượng |
| --- | --- | --- | --- |
| D1 ảnh/PDF gốc | Sức khỏe | P1 | `<N hồ sơ x MB; VERIFY:>` |
| D2 OCR/trích xuất | Sức khỏe | P1 | `<VERIFY:>` |
| D3 dữ liệu lâm sàng xác nhận | Sức khỏe | P1 | `<VERIFY:>` |
| D4 danh tính | PII | P1, P4 | `<N người dùng>` |
| D5 dữ liệu kỹ thuật | PII | P1 | `<VERIFY:>` |
| D6 hồ sơ trẻ em | Sức khỏe + trẻ em | như D1-D4 | `<VERIFY:>` |
| D7 prompt/phản hồi đã redact | Có thể còn PHI gián tiếp | P2, P3 | `<tokens/tháng; VERIFY:>` |
| D8-D9 audit/log đã che | Khác | P1 | `<VERIFY:>` |
| D10 analytics giả danh | Khác (`VERIFY:`) | P1 | k >= 10 |
| D11 dữ liệu tặng đã khử định danh | Sức khỏe đã khử ID | P5 | chỉ opt-in |
| D12 backup | Sức khỏe + PII | P1 | PITR 35 ngày |

Giai đoạn hiện tại: 0 bản ghi thật. Số liệu thật phải điền trước khi nộp.

## 5. Bảo vệ pháp lý ở nước nhận

Chưa có đánh giá pháp lý. Cần luật sư rà soát (`VERIFY:`): luật bảo vệ dữ liệu của Singapore (PDPA) và của quốc gia xử lý LLM; khả năng truy cập của chính quyền; cơ chế thực thi quyền chủ thể; sub-processor của AWS. Cần ký DPA với từng bên nhận (an ninh, sub-processor, xóa dữ liệu, không huấn luyện trên dữ liệu MediLens).

## 6. Biện pháp kỹ thuật và tổ chức (bằng chứng trong repo)

| Biện pháp | Bằng chứng |
| --- | --- |
| Mã hóa KMS, một CMK cho mỗi lớp dữ liệu | `infra/terraform/modules/storage/main.tf` |
| Per-profile DEK và crypto-shredding khi xóa | `apps/phi-service/src/medilens_phi/crypto.py`, `apps/phi-service/src/medilens_phi/service.py` |
| PHI Service là cổng duy nhất tới C4 | `apps/phi-service/README.md` |
| Redact PII trước mọi gọi LLM, fail-closed (SEC-AI-02) | `apps/ai-gateway/src/medilens_ai_gateway/redaction.py`, `apps/ai-gateway/src/medilens_ai_gateway/gateway.py` |
| Chỉ AI Gateway được gọi Bedrock; các role khác bị Deny | `infra/terraform/envs/staging/services-phi-ai.tf` |
| Bedrock qua VPC interface endpoint; worker không có route internet | `infra/terraform/modules/network/main.tf` |
| Tách dịch vụ PHI và AI Gateway | `infra/terraform/envs/staging/services-phi-ai.tf` |
| WAF, Security Hub, GuardDuty, Config | `infra/terraform/modules/edge-security/` |
| Vùng AWS là một biến Terraform, khóa vùng | `docs/architecture/adr/0004-region-and-bedrock.md` |
| Bằng chứng an ninh ASVS L2 | `docs/security/evidence-pack.md` |
| Quản trị AI | `.claude/skills/medilens-regulatory-privacy-officer/references/ai-governance.md` |

Tổ chức (chưa có, cần người thật): DPA, danh sách sub-processor, chỉ định DPO, đào tạo.

## 7. Consent liên kết

Consent tách riêng theo mục đích, không tick sẵn, có phiên bản + thời điểm, rút lại được (BR-002; `docs/brd/business-rules.md`). Cần một consent riêng nêu rõ "xử lý ở nước ngoài" (Singapore, nhà cung cấp LLM), mẫu ở `.claude/skills/medilens-regulatory-privacy-officer/assets/consent-texts-vi-en.md`. Trẻ em: consent của người giám hộ (BR-001). Opt-in riêng cho P5 (BR-034). Bằng chứng consent thật và thông báo quyền riêng tư đã công bố: chưa có (`____`).

## 8. Đánh giá rủi ro và giảm thiểu

| Rủi ro | Mức (thô) | Giảm thiểu | Còn lại |
| --- | --- | --- | --- |
| Chính quyền nước nhận truy cập dữ liệu | Trung bình | KMS CMK, DEK theo hồ sơ, DPA, rà soát pháp lý | `VERIFY:` |
| Lộ PII qua prompt LLM | Trung bình | Redact fail-closed, vùng không internet; redact rule-based chỉ là lớp đầu | PHI gián tiếp có thể còn |
| Nhà cung cấp huấn luyện trên dữ liệu | Thấp nếu có điều khoản | Điều khoản trong DPA | Chưa ký |
| Cross-region inference chuyển dữ liệu tới vùng khác | Trung bình | ADR-012: ưu tiên mô hình khác thay vì cross-region; chỉ dùng sau khi REG xác nhận | Chưa chốt |
| Khó thực hiện DSR khi dữ liệu ở nước ngoài | Thấp | Quy trình DSR, crypto-shredding, backup hết hạn 35 ngày | Kiểm thử DSR |
| Vi phạm tại bên nhận | Thấp-TB | Báo cáo 72 giờ, điều khoản thông báo trong DPA | Chưa ký |

Chi tiết rủi ro cho chủ thể: xem [DPIA-v0.md](DPIA-v0.md).

## 9. Quyền chủ thể và ứng phó sự cố

DSR (truy cập, sửa, xóa, rút consent) thực hiện qua quy trình PB-06; xóa bằng crypto-shredding gồm cả bản sao ở nước ngoài. Sự cố: thông báo cơ quan trong 72 giờ (Form 08, `VERIFY:`), hợp đồng buộc bên nhận báo ngay.

## 10. Nộp hồ sơ

| Việc | Người | Hạn | Trạng thái |
| --- | --- | --- | --- |
| Điền placeholder, số liệu thật | DPO | trước khi có dữ liệu thật | Chưa làm |
| Luật sư rà soát (thủ tục, cơ quan, mẫu) | Luật sư + REG | trước khi nộp | Chưa làm |
| Ký DPA, điều khoản không huấn luyện | Người có thẩm quyền | trước khi có dữ liệu thật | Chưa làm |
| **Nộp hồ sơ** | **DPO (người thật)** | **ngày bắt đầu xử lý thật + 60 ngày** | **Chưa nộp** |
| Ghi ngày nộp, người nộp, số tiếp nhận | DPO | sau khi nộp | `____` |
| Cập nhật khi đổi nhà nhận/vùng/mục đích | DPO + REG | khi thay đổi | |

Agent không nộp và không được tuyên bố đã nộp.
