# Vulnerability Disclosure Policy / Chính sách công bố lỗ hổng

> **DRAFT — owner sets contacts and publishes (human)**
> **BẢN NHÁP — chủ sản phẩm thiết lập liên hệ và công bố (người thực hiện)**

Placeholders: `security@example.invalid` and `medilens.example.invalid` are fake. The owner must replace them with the real mailbox and URLs before launch, and must keep `apps/web/public/.well-known/security.txt` in sync with this file.
Các placeholder `security@example.invalid` và `medilens.example.invalid` là giả. Chủ sản phẩm phải thay bằng địa chỉ và URL thật trước khi ra mắt, đồng thời giữ `apps/web/public/.well-known/security.txt` khớp với tài liệu này.

---

## 1. Tiếng Việt

### 1.1 Mục đích
MediLens giúp người bệnh hiểu hồ sơ y tế của họ. Chúng tôi hoan nghênh báo cáo lỗ hổng bảo mật có trách nhiệm để bảo vệ dữ liệu sức khỏe nhạy cảm.

### 1.2 Phạm vi
**Trong phạm vi**
- Các ứng dụng web và API của MediLens (`apps/web`, `apps/api`, `apps/worker`, `apps/ai-gateway`, `apps/phi-service`) trên môi trường được chỉ định là kiểm thử.
- Lỗi xác thực, phân quyền (IDOR), lộ dữ liệu, injection, XSS, SSRF, lỗi cấu hình và lỗi trong xử lý tệp tải lên.

**Ngoài phạm vi**
- Kiểm thử bằng **dữ liệu bệnh nhân thật**. Không truy cập, sao chép, chỉnh sửa hoặc xóa hồ sơ của người khác. Nếu vô tình gặp dữ liệu thật, dừng lại và báo cáo ngay.
- **Tấn công xã hội** (lừa đảo, giả mạo nhân viên, dụ dỗ người dùng hoặc nhân viên cung cấp thông tin/mật khẩu).
- **Từ chối dịch vụ** (DoS/DDoS), kiểm thử tải hoặc gây quá tải hệ thống.
- Truy cập vượt quá mức cần để chứng minh lỗ hổng, sửa đổi hoặc phá hủy dữ liệu, tác động đến người dùng khác.
- Hạ tầng và nhà cung cấp bên thứ ba (AWS, nhà cung cấp OCR/LLM) trừ khi có thông báo riêng.
- Lỗ hổng chỉ dựa trên phiên bản phần mềm mà không chứng minh được khai thác, báo cáo tự động không kèm bằng chứng, và thiếu cấu hình email/header không gây hại.

### 1.3 Bảo vệ pháp lý (safe harbour)
Nếu bạn làm theo chính sách này, thiện chí và trong phạm vi trên, MediLens sẽ không khởi kiện hoặc yêu cầu cơ quan chức năng xử lý bạn về hành vi kiểm thử đó, và sẽ không xem đó là vi phạm điều khoản sử dụng. Chính sách này không cho phép vi phạm pháp luật Việt Nam; nếu có nghi ngờ, hãy hỏi chúng tôi trước khi tiếp tục.

### 1.4 Cách báo cáo
- Gửi email tới: `security@example.invalid` (**placeholder**, chủ sản phẩm thay bằng địa chỉ thật).
- Dùng tiếng Việt hoặc tiếng Anh.
- Không công khai lỗ hổng (trên mạng xã hội, diễn đàn, blog) trước khi chúng tôi xác nhận đã khắc phục hoặc hết thời hạn ở mục 1.6.
- Mã hóa email là khuyến nghị, không bắt buộc. Khóa công khai sẽ được công bố khi có.

### 1.5 Nội dung báo cáo nên có
1. Mô tả ngắn gọn lỗ hổng và tác động có thể xảy ra.
2. Các bước tái hiện, đầy đủ và có thể lặp lại, kèm URL/endpoint và tài khoản thử nghiệm (tự tạo).
3. Bằng chứng: ảnh chụp, đoạn request/response, log (đã che thông tin cá nhân).
4. Phiên bản hoặc commit (nếu biết), môi trường đã kiểm thử và thời điểm.
5. Đề xuất khắc phục (nếu có) và thông tin liên hệ để chúng tôi hỏi thêm.
6. Cho biết bạn có muốn được ghi nhận tên khi công bố hay không.

**Không** gửi dữ liệu bệnh nhân thật trong báo cáo. Nếu bắt buộc phải minh họa, hãy che hoặc thay bằng dữ liệu giả.

### 1.6 Thời gian phản hồi và khắc phục
| Giai đoạn | Mục tiêu |
|---|---|
| Xác nhận đã nhận báo cáo | trong vòng **72 giờ** |
| Phân loại (triage) và thông báo mức độ | trong vòng **5 ngày làm việc** sau khi xác nhận |
| Khắc phục theo mức CVSS (xem bảng dưới) | Critical: **24 giờ** (hoặc biện pháp giảm thiểu); High: **7 ngày**; Medium: **30 ngày**; Low: **90 ngày** hoặc chấp nhận rủi ro có tài liệu |

Mức độ theo CVSS đồng bộ với `docs/plan/project-plan.vi.md` mục 20.4.

### 1.7 Công bố có điều phối
- Thời hạn mặc định: **90 ngày** kể từ khi xác nhận báo cáo. Chúng tôi có thể đề nghị gia hạn nếu cần thời gian để khắc phục an toàn, và bạn có thể đề nghị công bố sớm nếu lỗ hổng đang bị khai thác.
- Khi đã khắc phục, chúng tôi sẽ thông báo cho bạn và cùng xác định thời điểm công bố.
- Nếu sự cố liên quan đến dữ liệu cá nhân, MediLens sẽ thông báo cho cơ quan và người bị ảnh hưởng theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP (thông báo trong vòng 72 giờ kể từ khi phát hiện).

### 1.8 Không có tiền thưởng
MediLens **hiện không có chương trình tiền thưởng** (bounty). Chúng tôi có thể ghi nhận công lao của bạn trên trang cảm ơn nếu bạn đồng ý, nhưng không hứa hẹn thanh toán.

### 1.9 Liên hệ
`security@example.invalid` (placeholder).

---

## 2. English

### 2.1 Purpose
MediLens helps patients understand their medical records. We welcome responsible reports of security vulnerabilities that help protect sensitive health data.

### 2.2 Scope
**In scope**
- MediLens web and API applications (`apps/web`, `apps/api`, `apps/worker`, `apps/ai-gateway`, `apps/phi-service`) on the environments designated for testing.
- Authentication and authorisation flaws (including IDOR), data exposure, injection, XSS, SSRF, misconfiguration and unsafe file-upload handling.

**Out of scope**
- Testing with **real patient data**. Do not access, copy, modify or delete anyone else's records. If you accidentally encounter real patient data, stop and report it to us immediately.
- **Social engineering** (phishing, impersonating staff, tricking users or staff into giving credentials or information).
- **Denial of service** (DoS/DDoS), load testing or any action that degrades the service.
- Access beyond what is needed to demonstrate the issue, changing or destroying data, or affecting other users.
- Third-party infrastructure and providers (AWS, OCR/LLM vendors) unless separately agreed.
- Reports based only on software version numbers without a demonstrated issue, automated scanner output without evidence, and missing email or header hygiene with no demonstrated harm.

### 2.3 Safe harbour
If you act in good faith and stay within this policy, MediLens will not pursue legal action against you for that testing and will not ask law enforcement to act against you for it, and we will not treat it as a breach of our terms of use. This policy does not authorise any activity that is unlawful under Vietnamese law; if you are unsure, ask us before you continue.

### 2.4 How to report
- Email: `security@example.invalid` (**placeholder**; the owner replaces it with the real mailbox).
- You may write in Vietnamese or English.
- Please do not publicly disclose the issue (social media, forums, blogs) until we confirm it is fixed or the timeline in section 2.6 has passed.
- Encryption is encouraged but not required. A public key will be published when available.

### 2.5 What to include
1. A short description of the issue and its likely impact.
2. Clear, repeatable steps, with the URL or endpoint and test accounts that you created yourself.
3. Evidence: screenshots, request/response excerpts, logs (with personal information redacted).
4. Version or commit (if known), environment tested and timestamp.
5. Suggested fix (optional) and contact details for follow-up questions.
6. Whether you want to be credited when we publish.

**Do not** include real patient data in a report. If you must illustrate something, redact it or replace it with synthetic data.

### 2.6 Response and fix targets
| Stage | Target |
|---|---|
| Acknowledge receipt | within **72 hours** |
| Triage and severity confirmation | within **5 working days** of acknowledgement |
| Fix by CVSS severity (see below) | Critical: **24 hours** (or a mitigation); High: **7 days**; Medium: **30 days**; Low: **90 days** or documented risk acceptance |

Severity levels follow `docs/plan/project-plan.en.md` section 20.4.

### 2.7 Coordinated disclosure
- Default timeline: **90 days** from acknowledgement. We may ask for more time if a fix needs to be done safely, and you may ask for earlier disclosure if the issue is being actively exploited.
- Once fixed, we will tell you and agree on a publication date together.
- If an incident involves personal data, MediLens will notify the authority and affected individuals as required by the Law on Personal Data Protection 91/2025/QH15 and Decree 356/2025/ND-CP (breach notice within 72 hours of detection).

### 2.8 No bounty
MediLens **does not currently offer a bug bounty**. With your consent we can acknowledge your contribution on a thanks page, but we make no promise of payment.

### 2.9 Contact
`security@example.invalid` (placeholder).
