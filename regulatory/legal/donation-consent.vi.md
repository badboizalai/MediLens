# Đồng ý đóng góp dữ liệu (tùy chọn) - VI

> **BẢN NHÁP chờ DPO/pháp chế duyệt.** Do agent AI soạn; không phải tư vấn pháp lý; chưa được phê duyệt. Không hiển thị cho người dùng hay dùng với dữ liệu thật cho đến khi DPO/pháp chế (người thật) ký duyệt. Phiên bản `donation-consent-v0.1-draft`. Bản tiếng Anh: [donation-consent.en.md](donation-consent.en.md). Liên quan: [consent.md](consent.md) (C3), [privacy-notice.md](privacy-notice.md), [OTIA](../privacy/OTIA.md), [DPIA v1](../privacy/DPIA-v1.md). Căn cứ cần xác minh: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025 (đồng ý riêng, rõ ràng cho dữ liệu sức khỏe nhạy cảm).

## 1. Chúng tôi đề nghị gì
Bạn có thể chọn đóng góp **bản đã khử định danh** của các hồ sơ bạn đã xem lại và xác nhận trong MediLens. Đây là một lựa chọn riêng. Lựa chọn này **tắt cho đến khi bạn tự bật**, và không bao giờ gộp với Điều khoản sử dụng, Thông báo quyền riêng tư hay bất kỳ đồng ý nào khác.

**Từ chối là miễn phí.** Nếu bạn không đóng góp, hoặc ngừng đóng góp sau này, bạn vẫn dùng mọi tính năng của MediLens như trước.

## 2. Mục đích (chỉ mục đích này)
- Đánh giá và cải thiện mô hình của MediLens (đọc tài liệu, trích xuất thông tin, gắn phát hiện với vùng cơ thể).
- Dữ liệu đóng góp **không bao giờ được dùng để ra quyết định về bạn**, và trong bộ dữ liệu không liên kết ngược về tài khoản của bạn.
- Dữ liệu đóng góp **không bao giờ được bán** và không dùng cho quảng cáo.
- MediLens giúp bạn hiểu hồ sơ của mình; MediLens không chẩn đoán. Dữ liệu đóng góp không thay đổi điều đó. <!-- claims-ok -->

## 3. Dữ liệu nào
- Có: các hồ sơ bạn đã **xác nhận** ở màn hình xem lại (thông tin đã trích xuất như phát hiện, mã, vùng cơ thể, ngày) và, khi cần cho mô hình đọc tài liệu, ảnh trang sau khi đã che.
- Không có: thông tin tài khoản (email, đăng nhập), thông tin thanh toán, hồ sơ chưa xác nhận, hồ sơ bạn đã xóa.
- Hồ sơ của trẻ em (người chưa thành niên) **không** được đưa vào, kể cả khi người giám hộ đã đồng ý.

## 4. Cách khử định danh (tóm tắt)
Trước khi một hồ sơ vào bộ dữ liệu:
- xóa hoặc che định danh trực tiếp: họ tên, số giấy tờ/số bảo hiểm, điện thoại, email, địa chỉ, mã bệnh nhân của cơ sở y tế, chữ ký và ảnh khuôn mặt;
- làm thô ngày tháng (ví dụ chỉ giữ năm hoặc khoảng thời gian) và khái quát hóa hoặc bỏ các giá trị hiếm có thể làm lộ một người;
- bản sao nhận một mã ngẫu nhiên trong bộ dữ liệu, không phải mã tài khoản của bạn;
- một người kiểm tra mẫu để tìm định danh còn sót trước khi phát hành phiên bản bộ dữ liệu.

Khử định danh làm giảm rủi ro nhận dạng lại, nhưng không đưa rủi ro về bằng không. Chi tiết: `<tiêu chuẩn khử định danh và quy trình QA - data curator bổ sung liên kết>`.

## 5. Ai được truy cập
- Chỉ một nhóm nhỏ có danh sách của MediLens (quản lý dữ liệu và ML), có cam kết bảo mật, mọi truy cập được ghi nhật ký.
- Người gán nhãn có thể xem bản đã khử định danh theo thỏa thuận bảo mật (NDA).
- Không công ty nào khác nhận bộ dữ liệu. Nhà cung cấp mô hình AI mà dịch vụ sử dụng không được dùng dữ liệu của bạn để huấn luyện mô hình của họ.

## 6. Thời gian lưu giữ
- Bản đã khử định danh được giữ trong thời gian phiên bản bộ dữ liệu chứa nó còn được dùng, tối đa `<thời hạn - DPO quyết định>`.
- Mỗi phiên bản bộ dữ liệu được ghi trong Dataset Card (nguồn, thời điểm đồng ý, kết quả kiểm tra khử định danh).

## 7. Nơi xử lý dữ liệu (ở nước ngoài)
Bộ dữ liệu được lưu và xử lý trên hạ tầng đám mây ngoài Việt Nam, hiện dự kiến tại `<vùng/quốc gia - cần xác nhận, dự kiến Singapore>`. Xem hồ sơ đánh giá tác động chuyển dữ liệu ra nước ngoài: [OTIA](../privacy/OTIA.md).

## 8. Rút lại đồng ý
- **Cách rút:** Cài đặt > Quyền riêng tư > tắt "Tặng bản đã khử định danh để cải thiện mô hình", hoặc `POST /v1/me/consents/data_donation/withdraw`. Hệ thống ghi lại thời điểm bạn rút.
- **Hệ quả, nói thẳng:**
  - dữ liệu của bạn **bị loại khỏi phiên bản bộ dữ liệu tiếp theo** và mọi phiên bản sau đó;
  - các phiên bản bộ dữ liệu đã tạo trước khi bạn rút không bị sửa, và **các mô hình đã huấn luyện trên đó không được huấn luyện lại**, vì bản sao không thể liên kết ngược về bạn;
  - rút lại đồng ý không xóa hồ sơ trong tài khoản của bạn. Để xóa tài khoản và dữ liệu, dùng Cài đặt > Xóa tài khoản (`DELETE /v1/me`).
- Bạn có thể bật lại bất cứ lúc nào; chỉ các phiên bản bộ dữ liệu tạo sau thời điểm đó mới dùng dữ liệu của bạn.

## 9. Câu đồng ý hiển thị trong ứng dụng
"Tôi đồng ý đóng góp bản đã khử định danh của hồ sơ đã được tôi xác nhận để đánh giá và cải thiện mô hình của MediLens. Không đồng ý không ảnh hưởng đến việc dùng dịch vụ."

## 10. Liên hệ
- Người phụ trách bảo vệ dữ liệu (DPO): `<họ tên, email>`
- Bên kiểm soát dữ liệu: `<pháp nhân, địa chỉ>`

---
Ký duyệt (chỉ người thật): DPO `________` ngày `____` · Pháp chế `________` ngày `____`
