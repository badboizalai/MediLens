# Xem ảnh CT (minh họa): cách sử dụng (VI)

> Bản nháp để Cán bộ An toàn lâm sàng và phụ trách pháp lý rà soát. Chưa đăng cho người dùng. Tính năng đang thử nghiệm (beta) và nằm sau cờ tính năng. Ảnh minh họa là chỗ giữ chỗ. Thuật ngữ theo bảng thuật ngữ VI–EN (`docs/brd/glossary-vi-en.md`). Xem thêm [hướng dẫn sử dụng](user-guide.vi.md) và [hướng dẫn nhập hồ sơ số](digital-import.vi.md).

Trình xem CT cho phép bạn xem từng lát cắt của ảnh CT của chính bạn và xem một **hình minh họa 3D** được dựng từ ảnh đó. Mục đích là giúp bạn hiểu hồ sơ, cùng với lời giải thích của bác sĩ.

**Chỉ để minh họa. Không phải kết quả đọc phim, và không chẩn đoán.** Bác sĩ của bạn là người đọc ảnh CT. <!-- claims-ok -->

## 1. Trình xem CT là gì, và không phải là gì
| Đây là | Đây không phải |
|---|---|
| Cách lướt qua các lát cắt của ảnh CT, đúng như ảnh đã lưu | Việc đọc ảnh CT của bạn bởi MediLens hay AI |
| Hình minh họa 3D của các cơ quan, được tạo hình từ ảnh CT | Công cụ đo đạc: không hiển thị kích thước, thể tích hay điểm số |
| Nơi các phát hiện đã ghi trong báo cáo của bác sĩ được hiển thị trên cơ thể | Nguồn phát hiện mới. Phát hiện chỉ đến từ báo cáo bằng văn bản |

- MediLens **không** phát hiện, khoanh vùng hay đo bất cứ thứ gì trên ảnh CT của bạn. <!-- claims-ok -->
- MediLens **không** cho biết bạn mắc bệnh gì, mức độ nghiêm trọng ra sao, hay điều gì sẽ xảy ra tiếp theo. <!-- claims-ok -->
- Mô hình 3D **không** phải bản sao chính xác của cơ thể bạn. Vị trí và hình dạng chỉ mang tính gần đúng.

## 2. Khi nào bạn dùng được
- Trình xem CT đang ở giai đoạn **thử nghiệm (beta)**. Tính năng được bật bằng **cờ tính năng**, nên bạn có thể chưa thấy nó, ngay cả khi các tính năng khác đã bật cho bạn.
- Nếu bạn không thấy mục CT, tài khoản của bạn chưa được bật. Điều này không có nghĩa tài khoản có lỗi.

## 3. Tải lên một chuỗi ảnh CT
1. Xuất ảnh CT thành **một tệp ZIP**. Tệp ZIP phải chứa một chuỗi ảnh (tập các lát cắt của cùng một lần chụp).
2. Tệp ZIP tối đa **1 GB**. Tệp lớn hơn sẽ bị từ chối và không có hồ sơ nào được tạo.
3. Tải tệp ZIP lên. Trạng thái hiển thị từng bước, giống như các hồ sơ khác.
4. **Dữ liệu định danh được xóa trước khi xử lý.** Tên, ngày sinh, mã bệnh nhân, tên cơ sở y tế và các thông tin tương tự được gỡ khỏi tệp ảnh và chữ in trên ảnh trước mọi bước xử lý khác. <!-- claims-ok -->
5. Nếu tệp bị từ chối, nó sẽ không được đọc. Bạn có thể tải lại sau khi sửa lỗi.

Trước khi tải lên, chỉ dùng ảnh CT là của chính bạn và bạn có quyền chia sẻ. Không tải ảnh của người khác.

## 4. Các thao tác cơ bản khi xem lát cắt
- **Lướt** qua các lát cắt bằng con lăn chuột, thanh trượt, hoặc **phím mũi tên lên và xuống**.
- **Chế độ hiển thị (window preset)** thay đổi độ sáng và độ tương phản của ảnh, để mô mềm, xương hoặc phổi dễ nhìn hơn. Chế độ này chỉ thay đổi cách ảnh trông. Nó không đánh dấu điều gì là bất thường.
- **Phóng to, thu nhỏ** để xem kỹ một phần của lát cắt.
- Nhãn phía trên mỗi lát cắt ghi **"Hình minh họa"**. Các lát cắt được hiển thị như đã lưu; ứng dụng không đọc chúng.

## 5. Mô hình 3D dựng từ ảnh CT của bạn
- Mô hình 3D được dựng từ hình dạng các cơ quan của bạn trong ảnh CT. Mô hình được hiển thị như hình minh họa, kèm ghi chú **"Hình minh họa dựng từ ảnh chụp của bạn — không phải chẩn đoán"**. <!-- claims-ok -->
- Kéo để xoay. Bấm vào một vùng có màu trong danh sách để xem tên vùng đó.
- Phần của mô hình không khớp được với vùng cơ thể nào sẽ **bị ẩn**, và màn hình cho biết có bao nhiêu phần bị ẩn.
- Khi mô hình đang tải, hoặc chưa sẵn sàng, màn hình sẽ thông báo. Những gì bạn thấy lúc đó **không** phải là ảnh CT của bạn.

## 6. Chế độ so sánh (dự kiến)
- Chế độ so sánh đang được lên kế hoạch, chưa có sẵn. Khi bật, một bên hiển thị cơ thể **mẫu chung**, bên kia hiển thị **hình minh họa 3D dựng từ ảnh CT của bạn**.
- Hai bên được đặt ở vị trí gần đúng. Sự khác biệt giữa hai bên đến từ cách hình được tạo. Đây **không phải** một phép đo, và bạn không nên đọc nó như một thay đổi trên cơ thể mình.
- Hãy kiểm tra nhãn của mỗi bên và ngày chụp trước khi so sánh.

## 7. Phát hiện đến từ báo cáo bằng văn bản
- Khi một phát hiện được hiển thị trên cơ thể, nó đến từ **báo cáo bằng văn bản** do bác sĩ viết, sau khi bạn đã kiểm tra.
- Trình xem CT không thêm phát hiện nào từ chính ảnh. Nếu báo cáo không nhắc đến điều gì, MediLens không hiển thị điều đó.
- Báo cáo của bác sĩ là nguồn bạn nên tin cậy. Hãy hỏi bác sĩ về ý nghĩa của nó.

## 8. Quyền riêng tư và xóa dữ liệu
- Ảnh CT là dữ liệu sức khỏe. Chỉ bạn mới xem được, trừ khi bạn chia sẻ.
- Dữ liệu định danh được xóa trước khi xử lý. Các bản sao được giữ để hiển thị cũng không chứa dữ liệu này. <!-- claims-ok -->
- Bạn có thể **xóa** ảnh CT của mình bất cứ lúc nào trong tài khoản. Khi xóa, ảnh, các lát cắt và mô hình 3D được tạo từ ảnh sẽ bị gỡ bỏ. Các bản sao trong bản sao lưu được gỡ theo lịch sao lưu thông thường.
- Việc đóng góp bản sao là một lựa chọn riêng, không bắt buộc, trong **Cài đặt > Quyền riêng tư**. Không có ô nào được chọn sẵn cho bạn.

## 9. Nếu có điều gì đó trông không đúng
- Nếu một lát cắt, một mô hình hay một nhãn trông sai, hoặc không khớp với báo cáo, **đừng dựa vào nó**.
- Hãy cho chúng tôi biết bạn đã thấy gì qua kênh góp ý hiển thị trong ứng dụng, hoặc qua đầu mối hỗ trợ của bạn. Đừng ghi tên hay thông tin cá nhân vào phần mô tả.
- **Hãy hỏi bác sĩ** về ý nghĩa ảnh CT và báo cáo của bạn. Chỉ bác sĩ mới giải thích được tình trạng của bạn.

## 10. MediLens KHÔNG làm gì
- Không đọc ảnh CT của bạn, và không phát hiện, khoanh vùng, đo đạc hay chẩn đoán bất cứ điều gì trên ảnh. <!-- claims-ok -->
- Không hiển thị kích thước, thể tích, giá trị mật độ hay thay đổi giữa các lần chụp. <!-- claims-ok -->
- Không gợi ý thuốc, liều thuốc, phác đồ điều trị, hay việc có nên ngừng hoặc đổi thuốc không.
- Không dự đoán bệnh sẽ tiến triển thế nào hoặc kéo dài bao lâu.
- Không thay thế báo cáo chẩn đoán hình ảnh hay lời khuyên của bác sĩ. <!-- claims-ok -->
- **Trong trường hợp khẩn cấp (ví dụ đau ngực dữ dội, khó thở, chảy máu nhiều), hãy gọi 115 hoặc đến cơ sở cấp cứu gần nhất. Không dùng ứng dụng này.**

---
Quay lại: [hướng dẫn sử dụng (VI)](user-guide.vi.md) · [nhập hồ sơ số (VI)](digital-import.vi.md) · [câu hỏi thường gặp (VI)](faq.vi.md)
