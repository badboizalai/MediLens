# Nhập hồ sơ số: tệp PDF, Word và FHIR (VI)

> Bản nháp để Cán bộ An toàn lâm sàng và phụ trách pháp lý rà soát. Chưa đăng cho người dùng. Ảnh minh họa là chỗ giữ chỗ. Thuật ngữ theo bảng thuật ngữ VI–EN (`docs/brd/glossary-vi-en.md`). Xem thêm [hướng dẫn sử dụng](user-guide.vi.md) và [câu hỏi thường gặp](faq.vi.md).

Một số hồ sơ đã tồn tại dưới dạng tệp số: PDF tải từ cổng bệnh viện, tài liệu Word, hoặc tệp FHIR do một hệ thống xuất ra. Bạn có thể thêm các tệp này vào MediLens thay vì chụp ảnh. MediLens đọc văn bản trong tệp, sau đó bạn kiểm tra kết quả trước khi nó có hiệu lực.

**Chỉ để minh họa, không thay thế bác sĩ của bạn.** <!-- claims-ok -->

## 1. Các loại tệp bạn có thể thêm
| Tệp | MediLens đọc gì | Ghi chú |
|---|---|---|
| **PDF có lớp văn bản** | Văn bản được lưu trong PDF | Văn bản được đọc trực tiếp, không đọc trang như hình ảnh. |
| **PDF scan** (ảnh của trang, không có văn bản) | Ảnh trang, như với ảnh chụp | Được đọc giống như ảnh chụp. |
| **Tài liệu Word (.docx)** | Văn bản trong phần nội dung tài liệu | Hình ảnh và đối tượng nhúng trong tệp không được đọc. |
| **Gói FHIR R4 dạng JSON (.json)** | Các mục Condition, Observation và Procedure | Tệp JSON khác bị từ chối. |
| Ảnh JPG, PNG, HEIC | Hình ảnh | Xem [hướng dẫn chụp ảnh](capture-guide.vi.md). |

## 2. Giới hạn
- **20 MB** mỗi tệp, áp dụng cho mọi loại.
- **FHIR JSON: 5 MB** mỗi tệp, tối đa 1.000 mục.
- **Word: 50 MB** nội dung sau khi giải nén.
- **Tối đa 50 trang** trong một tệp PDF.
- **Tối đa 30 tệp** mỗi lần tải lên. Mỗi tệp là một tài liệu. Muốn thêm nhiều hơn, hãy thêm từng tệp.

## 3. Những gì không được chấp nhận
- Tệp Word có **macro** (ví dụ `.docm`), đối tượng nhúng, hoặc liên kết tới tệp bên ngoài. Hãy lưu một bản không có macro và không có nội dung liên kết, rồi thêm lại.
- PDF bị **đặt mật khẩu hoặc mã hóa**, hoặc có **đoạn lệnh, hành động khởi chạy hoặc tệp nhúng**. Hãy lưu bản không khóa, hoặc chụp ảnh các trang.
- PDF dùng **object stream** (cấu trúc bên trong được nén). MediLens không kiểm tra an toàn được các tệp này nên sẽ từ chối (mã lý do `pdf_uninspectable`). Hãy chụp ảnh hoặc quét các trang rồi thêm các ảnh đó.
- PDF có dữ liệu thêm nằm sau phần cuối của tệp, hoặc tệp không đúng loại như tên đuôi của nó.
- Tệp FHIR không phải là **Bundle** R4.

Tệp bị từ chối sẽ không được đọc và không tạo hồ sơ nào. Tải lên hiển thị trạng thái bị từ chối.

## 4. Sau khi nhập
1. **Đọc.** Bạn thấy từng bước, giống như khi thêm ảnh.
2. **Kiểm tra hồ sơ.** Các giá trị MediLens tìm được xuất hiện trên màn hình **Kiểm tra hồ sơ**. Mỗi trường hiển thị nguồn gốc: *AI trích xuất*, *Bạn đã sửa* hoặc *Đã xác nhận*. Trường mà MediLens chưa chắc chắn được đánh dấu *Cần kiểm tra*.
3. **Đối chiếu với bản gốc.** Dùng **Xem trên trang** để xem giá trị được tìm thấy ở đâu, rồi đối chiếu với tệp gốc.
4. **Xác nhận.** Chỉ thông tin đã xác nhận mới hiển thị trên sơ đồ cơ thể và có thể chia sẻ.

Chỉ tệp FHIR mà tất cả mã đều là mã tim mạch mới được ánh xạ trực tiếp từ mã. Các tệp FHIR khác, kể cả tệp về răng và ung bướu, được đọc như văn bản, giống như PDF hoặc tài liệu Word. Dù bằng cách nào, dữ liệu nhập vẫn cần bạn xem xét.

## 5. Quyền riêng tư
- Tệp số là dữ liệu sức khỏe. Chỉ bạn xem được, trừ khi bạn chia sẻ.
- Trước khi tải lên, hãy xóa tên và số định danh của người khác khỏi tệp nếu không cần thiết.
- Tặng bản sao là lựa chọn riêng và tùy chọn trong **Cài đặt > Quyền riêng tư**. Không có ô nào được đánh sẵn.

## 6. MediLens KHÔNG làm gì
- Không cho bạn biết bạn mắc bệnh gì, và không chẩn đoán từ tệp. <!-- claims-ok -->
- Không gợi ý thuốc, liều thuốc, hay việc nên ngừng hoặc đổi thuốc.
- Không dự đoán bệnh sẽ tiến triển thế nào hoặc kéo dài bao lâu.
- Không kiểm tra tệp có đúng hay đủ hay không. Tệp có thể chứa nội dung sai hoặc đã cũ, hãy đối chiếu với hồ sơ gốc.
- Không đọc hình ảnh trong tệp Word, hoặc các loại tài nguyên FHIR khác ngoài Condition, Observation và Procedure.
- **Khi cấp cứu (ví dụ đau ngực dữ dội, khó thở, chảy máu nhiều), gọi 115 hoặc đến cơ sở cấp cứu gần nhất. Đừng dùng ứng dụng này.**

---
Quay lại: [hướng dẫn sử dụng (VI)](user-guide.vi.md) · [hướng dẫn chụp ảnh (VI)](capture-guide.vi.md) · [câu hỏi thường gặp (VI)](faq.vi.md)
