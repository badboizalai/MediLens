# Thông báo quyền riêng tư / Privacy Notice

> **DRAFT — legal review and DPO sign-off required (human).** Bản nháp do agent AI soạn, không phải tư vấn pháp lý; mọi `VERIFY:`/`<placeholder>` phải được người thật xác nhận trước khi dùng dữ liệu thật. Phiên bản `privacy-v0.1-draft`. Nguồn: [data-inventory](../privacy/data-inventory.md), [DPIA v1](../privacy/DPIA-v1.md), [OTIA-decision](../privacy/OTIA-decision.md), `docs/data/dsr-store-inventory.md`; Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP (`VERIFY:` điều khoản cụ thể).

---
# TIẾNG VIỆT

## 1. Bên kiểm soát dữ liệu
`<tên pháp nhân/cá nhân vận hành>`, `<địa chỉ>`. Người phụ trách bảo vệ dữ liệu (DPO): `<tên DPO>`, `<email DPO>`.

## 2. Dữ liệu chúng tôi xử lý
| Nhóm | Ví dụ | Nhạy cảm? |
| --- | --- | --- |
| Hồ sơ sức khỏe | ảnh/PDF hồ sơ, văn bản OCR, kết quả trích xuất, mục bạn đã xác nhận, vùng cơ thể liên quan | Có (dữ liệu sức khỏe) |
| Danh tính | họ tên, email, số điện thoại, ngày sinh | Không |
| Kỹ thuật | IP, trình duyệt, thiết bị (đã che trong log) | Không |
| Hồ sơ người phụ thuộc | hồ sơ trẻ em do người giám hộ tạo | Có |
| Số liệu sử dụng giả danh | sự kiện dùng sản phẩm, không chứa nội dung hồ sơ | Không (nếu bạn đồng ý) |

Chúng tôi không lưu số định danh cá nhân (CCCD, bảo hiểm) nếu không cần cho tính năng.

## 3. Mục đích và căn cứ
| Mục đích | Căn cứ | Bắt buộc? |
| --- | --- | --- |
| Cung cấp dịch vụ: trích xuất, hiển thị, giải thích hồ sơ của bạn | Đồng ý rõ ràng (mục C1, [consent.md](consent.md)) | Cần để dùng dịch vụ |
| Xử lý bằng AI qua AI Gateway, gồm ở nước ngoài | Đồng ý rõ ràng (C2) | Cần khi nhà cung cấp ở nước ngoài |
| Cải thiện mô hình bằng bản đã khử định danh | Đồng ý riêng (C3) | Không |
| Phân tích sử dụng sản phẩm | Đồng ý riêng (C4) | Không |
| Tài khoản, liên hệ, bảo mật, chống lạm dụng | `<hợp đồng/lợi ích hợp pháp — luật sư xác nhận>` | Có |
| Nhật ký kiểm toán | `<nghĩa vụ pháp lý/lợi ích hợp pháp — luật sư xác nhận>` | Có |

MediLens chỉ minh họa và giải thích thông tin trong hồ sơ của bạn; không chẩn đoán, không đề xuất điều trị hay liều, không dự đoán diễn tiến (xem [Điều khoản](terms.md)). <!-- claims-ok -->

## 4. Bên nhận và nhà xử lý
Chỉ người bạn chọn chia sẻ (chỉ xem, có phạm vi, hết hạn tối đa 7 ngày) và các nhà xử lý theo hợp đồng: nhà cung cấp hạ tầng đám mây `<AWS, vùng>`, nhà cung cấp mô hình AI `<tên>`, nhà cung cấp email `<tên>`, nhà cung cấp đăng nhập `<tên>`. Chúng tôi không bán dữ liệu. Nhà cung cấp không được dùng dữ liệu của bạn để huấn luyện mô hình của họ (điều kiện hợp đồng `<DPA đã ký? — chưa>`).

## 5. Chuyển ra nước ngoài
Dữ liệu được lưu trên hạ tầng tại `<Singapore (ap-southeast-1)>` và có thể được gửi tới nhà cung cấp AI tại `<quốc gia>` sau khi che thông tin định danh. Chúng tôi lập và nộp hồ sơ đánh giá tác động chuyển dữ liệu ra nước ngoài trong thời hạn luật định (`VERIFY:` 60 ngày). Biện pháp bảo vệ: mã hóa khóa riêng, che thông tin trước khi gọi AI, truy cập tối thiểu, nhật ký kiểm toán.

## 6. Thời gian lưu giữ
| Dữ liệu | Thời gian |
| --- | --- |
| Hồ sơ, kết quả trích xuất, dữ liệu lâm sàng | Đến khi bạn xóa hoặc xóa tài khoản |
| Bản sao lưu | Hết hạn tự động trong tối đa 35 ngày sau khi xóa (`VERIFY:` đối chiếu cấu hình triển khai) |
| Log kỹ thuật | 30 ngày; bản đã che 1 năm |
| Prompt/phản hồi AI đã che | 30 ngày |
| Nhật ký kiểm toán (chỉ mã định danh giả danh, không nội dung hồ sơ) | 3 năm |
| Dữ liệu tặng (C3) | Đến khi rút đồng ý; `<thời hạn trong Dataset Card>` |
| Liên kết tải tệp gốc | 15 phút |

## 7. Quyền của bạn và cách thực hiện
| Quyền | Cách thực hiện |
| --- | --- |
| Truy cập, di chuyển dữ liệu | Tải xuống: `GET /v1/me/export` (Cài đặt > Xuất dữ liệu) |
| Rút lại đồng ý (từng mục đích) | Cài đặt > Quyền riêng tư; `POST /v1/me/consents/{type}/withdraw` |
| Xóa | Cài đặt > Xóa tài khoản; `DELETE /v1/me`. Hệ thống xóa vĩnh viễn dữ liệu ở mọi kho, kiểm tra lại và cấp biên nhận. Nhật ký kiểm toán được giữ với định danh giả danh; bản sao lưu hết hạn theo mục 6 |
| Chỉnh sửa | Sửa mục trích xuất/dữ liệu trên màn hình review |
| Hạn chế, phản đối, khiếu nại | Email `<email DPO>`; chúng tôi phản hồi trong `<thời hạn luật định — VERIFY:>` sau khi xác minh danh tính |
| Thu hồi chia sẻ | `DELETE /v1/shares/{share_id}` |

Bạn cũng có thể khiếu nại tới cơ quan có thẩm quyền `<tên cơ quan — VERIFY:>`.

## 8. Vi phạm dữ liệu
Nếu xảy ra vi phạm dữ liệu cá nhân, chúng tôi thông báo cho cơ quan có thẩm quyền trong vòng **72 giờ** kể từ khi phát hiện và thông báo cho bạn khi pháp luật yêu cầu hoặc khi rủi ro cao đối với bạn.

## 9. Trẻ em
Hồ sơ trẻ em chỉ do cha mẹ/người giám hộ tạo và đồng ý thay.

## 10. Thay đổi
Chúng tôi báo trước khi đổi mục đích, nhà cung cấp hay nước nhận; đồng ý mới được xin khi cần.

---
# ENGLISH

## 1. Data controller
`<operating legal entity/person>`, `<address>`. Data protection officer (DPO): `<DPO name>`, `<DPO email>`.

## 2. Data we process
| Category | Examples | Sensitive? |
| --- | --- | --- |
| Health records | record images/PDFs, OCR text, extraction results, items you confirmed, related body regions | Yes (health data) |
| Identity | name, email, phone, date of birth | No |
| Technical | IP, browser, device (masked in logs) | No |
| Dependant profiles | child profiles created by a guardian | Yes |
| Pseudonymised usage metrics | product usage events, no record content | No (if you agree) |

We do not store national ID or insurance numbers unless a feature needs them.

## 3. Purposes and legal basis
| Purpose | Basis | Required? |
| --- | --- | --- |
| Provide the service: extract, display and explain your records | Explicit consent (C1, [consent.md](consent.md)) | Needed to use the service |
| AI processing via the AI Gateway, incl. abroad | Explicit consent (C2) | Needed while providers are abroad |
| Improve models with de-identified copies | Separate consent (C3) | No |
| Product usage analytics | Separate consent (C4) | No |
| Account, contact, security, abuse prevention | `<contract/legitimate interest — lawyer to confirm>` | Yes |
| Audit log | `<legal obligation/legitimate interest — lawyer to confirm>` | Yes |

MediLens only illustrates and explains what is in your records; it does not diagnose, recommend treatment or doses, or predict outcomes (see the [Terms](terms.md)). <!-- claims-ok -->

## 4. Recipients and processors
Only people you choose to share with (view-only, scoped, expiring within 7 days at most) and contracted processors: cloud infrastructure provider `<AWS, region>`, AI model provider `<name>`, email provider `<name>`, sign-in provider `<name>`. We do not sell data. Providers may not train their models on your data (contract term; `<DPA signed? — not yet>`).

## 5. Transfers outside Vietnam
Data is stored on infrastructure in `<Singapore (ap-southeast-1)>` and may be sent to an AI provider in `<country>` after identifying details are masked. We prepare and file the overseas-transfer impact assessment within the legal deadline (`VERIFY:` 60 days). Safeguards: per-profile encryption keys, masking before AI calls, least-privilege access, audit logging.

## 6. Retention
| Data | Period |
| --- | --- |
| Records, extraction results, clinical data | Until you delete them or your account |
| Backups | Expire automatically within at most 35 days after deletion (`VERIFY:` against deployed config) |
| Technical logs | 30 days; masked copies 1 year |
| Masked AI prompts/responses | 30 days |
| Audit log (pseudonymised identifiers only, no record content) | 3 years |
| Donated data (C3) | Until you withdraw; `<period in Dataset Card>` |
| Original-file download links | 15 minutes |

## 7. Your rights and how to use them
| Right | How |
| --- | --- |
| Access, portability | Download: `GET /v1/me/export` (Settings > Export data) |
| Withdraw consent (per purpose) | Settings > Privacy; `POST /v1/me/consents/{type}/withdraw` |
| Erasure | Settings > Delete account; `DELETE /v1/me`. The system permanently deletes data from every store, re-checks, and issues a receipt. The audit log is kept with pseudonymised identifiers; backups expire per section 6 |
| Correction | Edit extracted items/data on the review screen |
| Restriction, objection, complaint | Email `<DPO email>`; we reply within `<legal deadline — VERIFY:>` after identity verification |
| Revoke a share | `DELETE /v1/shares/{share_id}` |

You may also complain to the competent authority `<authority name — VERIFY:>`.

## 8. Data breaches
If a personal-data breach occurs we notify the competent authority within **72 hours** of discovery, and notify you when the law requires or when the risk to you is high.

## 9. Children
Child profiles are created and consented to by a parent/guardian only.

## 10. Changes
We give notice before changing purposes, providers or destination countries and ask for fresh consent where needed.
