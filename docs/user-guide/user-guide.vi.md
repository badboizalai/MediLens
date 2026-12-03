# Hướng dẫn sử dụng MediLens (bản nháp)

> Bản nháp chờ Cố vấn an toàn lâm sàng và phụ trách pháp lý duyệt, chưa công bố cho người dùng. Ảnh chụp màn hình là chỗ giữ chỗ. Mục ghi **Sắp có** chưa dùng được trong ứng dụng. Thuật ngữ theo bảng thuật ngữ VI–EN (`docs/brd/glossary-vi-en.md`). Xem thêm [Câu hỏi thường gặp](faq.vi.md) và [chỉ mục tài liệu API](../api/README.md) cho nhà phát triển.

MediLens giúp bạn hiểu hồ sơ y tế của mình. Hãy dùng cùng lời khuyên của bác sĩ.

**Minh họa, không thay thế bác sĩ.** <!-- claims-ok -->

## MediLens không làm gì
- Không cho bạn biết bạn mắc bệnh gì. MediLens dùng cùng lời khuyên của bác sĩ, là hỗ trợ, không thay vai trò đó. <!-- claims-ok -->
- Không gợi ý thuốc, lượng thuốc, hay việc ngừng hoặc đổi thuốc.
- Không dự báo bệnh sẽ diễn tiến ra sao hay kéo dài bao lâu.
- Màu trên hình cơ thể chỉ minh họa những gì được ghi trong hồ sơ của bạn.
- **Khi khẩn cấp (ví dụ đau ngực dữ dội, khó thở, chảy máu nhiều), hãy gọi 115 hoặc đến cơ sở cấp cứu gần nhất. Đừng dùng ứng dụng này.**

MediLens không trả lời câu hỏi về lượng thuốc hoặc diễn tiến bệnh. Ứng dụng chỉ hiển thị những gì được ghi trong hồ sơ, bằng ngôn ngữ dễ hiểu, và nhắc bạn hỏi đội ngũ chăm sóc cho những câu hỏi đó. Nếu bạn mô tả dấu hiệu khẩn cấp, thông báo gọi 115 hiện trước tiên.

## 1. Đăng nhập
Mở MediLens và chọn **Tiếp tục đăng nhập**. Sau khi đăng nhập bạn thấy **Hồ sơ của bạn** cùng liên kết **Thêm hồ sơ**.
*[Ảnh giữ chỗ: trang đăng nhập với một nút "Tiếp tục đăng nhập".]*

## 2. Thêm hồ sơ
Mỗi lần tải lên là một **tài liệu y tế**: một ảnh, một tệp PDF, hoặc một tài liệu nhiều trang. Nút trong ứng dụng dùng từ "hồ sơ" cho việc này.

Lần đầu thêm hồ sơ, MediLens hỏi sự đồng ý của bạn trên màn hình **Trước khi thêm hồ sơ**. Mỗi lựa chọn là riêng biệt và không có ô nào được đánh dấu sẵn:
- **Cần để thêm hồ sơ:** *Xử lý hồ sơ sức khỏe để cung cấp MediLens*, và *Xử lý bằng AI và ở nước ngoài*. Thiếu hai lựa chọn này, bạn không thể tải lên.
- **Tùy chọn:** *Tặng bản đã khử định danh để cải thiện mô hình*, và *Phân tích sử dụng sản phẩm*.

Chọn những lựa chọn bạn đồng ý, rồi chọn **Lưu lựa chọn và tiếp tục**. Bạn có thể đổi sau tại Cài đặt > Quyền riêng tư (mục 10).

1. Chọn **Thêm hồ sơ** (trang có tiêu đề "Thêm hồ sơ y tế").
2. Chọn **Chụp ảnh** hoặc **Chọn tệp**, hoặc kéo thả tệp vào trang. Hỗ trợ JPG, PNG, HEIC hoặc PDF, tối đa 20 MB mỗi tệp và 30 trang mỗi tài liệu.
3. Xem danh sách **Các trang đã chọn**. Bạn có thể chuyển trang lên, xuống hoặc xóa.
4. Chọn **Tải lên**. Nếu mất kết nối, chọn **Thử lại**.

Nếu tệp sai định dạng, quá lớn, trống hoặc quá nhiều trang, bạn sẽ thấy thông báo nêu rõ tệp nào và vì sao. Tải cùng một tệp hai lần sẽ không tạo hồ sơ thứ hai.
*[Ảnh giữ chỗ: trang tải lên với ba trang đã chọn và khung mẹo chụp.]*

## 3. Chụp ảnh rõ (và xử lý ảnh bị mờ)
Xem [hướng dẫn chụp ảnh](capture-guide.vi.md). Tóm tắt: ánh sáng đều và sáng, đặt trang phẳng, giữ điện thoại thẳng phía trên, thấy đủ bốn góc, không dùng đèn flash trên giấy bóng, che tên người khác.

Khi hồ sơ đang được đọc, bạn thấy các bước **Đang chờ bắt đầu**, **Đang đọc hồ sơ** và **Đang tìm thông tin**. Việc này mất khoảng 2 phút và bạn có thể rời trang. Khi bản nháp sẵn sàng, ứng dụng hiện **Kiểm tra hồ sơ của bạn**.

Nếu không đọc được ảnh, màn hình hiện **Mình thử chụp lại nhé** kèm lý do:
- *Ảnh mờ*: chụp lại nơi đủ sáng, giữ máy song song với tờ giấy.
- *Ảnh quá tối*: chụp lại nơi sáng hơn, không dùng đèn flash trên giấy bóng.
- *Không thấy trang giấy tờ*: đặt cả trang vào khung hình.

Chọn **Chụp ảnh mới**. Điều này là bình thường, không phải lỗi của bạn. Nếu tệp không được nhận, bạn thấy **Chúng tôi chưa nhận được tệp này** và nút **Tải lên lại**.
*[Ảnh giữ chỗ: màn hình "Mình thử chụp lại nhé" với lý do ảnh mờ.]*

## 4. Kiểm tra và xác nhận các mục
Khi bản nháp sẵn sàng, chọn **Kiểm tra hồ sơ**. **Bản nháp** chưa xuất hiện trên hình cơ thể cho đến khi bạn xác nhận.
1. Mỗi mục cho biết nguồn: **AI trích xuất**, **Bạn đã sửa** hoặc **Đã xác nhận**. (Trích xuất là việc phần mềm đọc văn bản; phần mềm có thể đọc nhầm.)
2. Mục ghi **Cần kiểm tra** là mục MediLens chưa chắc chắn. Bạn bắt buộc phải kiểm tra các mục này.
3. Chọn **Xem trên trang** để xem trang gốc với vị trí được tô sáng. Nếu chưa xem được ảnh, màn hình sẽ báo.
4. Sửa giá trị rồi chọn **Lưu thay đổi**, hoặc chọn **Xác nhận giá trị này**.
5. Bộ đếm cho biết còn bao nhiêu mục. Khi hết, chọn **Xác nhận hồ sơ**. Nếu còn mục cần kiểm tra, màn hình liệt kê và chưa cho xác nhận.

Chỉ thông tin **đã xác nhận** mới xuất hiện trên hình cơ thể và có thể chia sẻ. Hãy kiểm tra từng mục vì AI có thể đọc sai.
*[Ảnh giữ chỗ: màn hình kiểm tra với một mục "Cần kiểm tra" màu vàng và ảnh trang gốc.]*

## 5. Đọc hình cơ thể
Mở trang cơ thể của hồ sơ. Bạn thấy mặt trước và mặt sau cơ thể, cùng danh sách **Vùng có ghi nhận**.
- Mỗi vùng có màu và luôn có nhãn chữ: *Theo dõi*, *Nhẹ*, *Trung bình*, *Nặng*, *Di căn / lan rộng*, *Tham khảo*. Đây là các **mức độ nghiêm trọng** được ghi trong hồ sơ của bạn. Màu không bao giờ là dấu hiệu duy nhất.
- **Di căn** chỉ xuất hiện khi hồ sơ của bạn ghi rõ.
- Trên thiết bị phù hợp bạn có thể dùng **chế độ 3D**: kéo để xoay, cuộn để phóng to, bấm vào vùng có màu, nhấn Escape để đặt lại. Có thể chọn **Chuyển sang bản đồ 2D** bất cứ lúc nào. Trên thiết bị yếu hoặc khi bật tiết kiệm dữ liệu, MediLens hiện bản đồ 2D và cho biết lý do.
- Hiện các mô hình 3D chỉ là hình khối đơn giản thay thế, chưa phải giải phẫu chi tiết.
- Mỗi màu thuộc một **vùng cơ thể**. Tên vùng lấy từ hồ sơ của bạn.

### Đơn vị chuyên khoa
**Đơn vị chuyên khoa** (Unit) là một màn hình xem theo từng chuyên khoa. Đơn vị chuyên khoa chỉ hiện những gì đã được xác nhận trong hồ sơ của bạn.
- **Sơ đồ răng (Nha khoa): đã có.** Mở trang sơ đồ răng của hồ sơ. Sơ đồ đánh số răng theo FDI (ví dụ răng 36 là răng hàm nhỏ thứ nhất hàm dưới bên trái). Các răng có ghi nhận được liệt kê, và khi chọn một răng bạn thấy ghi nhận của răng đó. Ghi nhận có thể là *sâu răng*, *trám răng* hoặc *mất răng*, theo đúng hồ sơ. Sơ đồ chỉ minh họa những gì hồ sơ ghi, không phải lời khuyên y tế.
- **Tóm tắt ung bướu: sắp có.** Tóm tắt sẽ hiện vị trí chính được ghi trong hồ sơ trước. Chi tiết được ẩn cho đến khi bạn chọn **Xem chi tiết**.
- **Tim mạch: sắp có.**

*[Ảnh giữ chỗ: bản đồ 2D với danh sách vùng. Ảnh thứ hai: chế độ 3D với một vùng được chọn. Ảnh thứ ba: sơ đồ răng với một răng được chọn.]*

## 6. So sánh hai lần khám
Mở trang dòng thời gian (**So sánh hai lần khám**). Chọn **Lần khám thứ nhất** và **Lần khám thứ hai**. Bạn thấy hình cơ thể của từng lần, danh sách mục **Chỉ có trong lần khám thứ nhất**, **Chỉ có trong lần khám thứ hai** hoặc **Có trong cả hai lần khám**, và các chỉ số đặt cạnh nhau. Nếu chỉ có một lần khám đã xác nhận thì chưa có gì để so sánh.

Danh sách chỉ nêu những gì mỗi hồ sơ nhắc đến, không cho biết điều gì tốt hơn hay xấu hơn. Hãy hỏi bác sĩ về ý nghĩa của chúng.
*[Ảnh giữ chỗ: dòng thời gian với hai lần khám và danh sách khác biệt.]*

## 7. Ghi nhận do bạn mô tả
Điều bạn tự mô tả về triệu chứng hoặc phát hiện được gọi là ghi nhận **do bạn mô tả**. Ghi nhận này luôn có nhãn **bạn mô tả**, không kèm mã y tế và không có màu mức độ. Trên bản đồ 2D nó hiện bằng kiểu trung tính, và trong danh sách vùng được đánh dấu *(bạn mô tả)*. Nếu không đặt được ghi nhận lên hình cơ thể, nó xuất hiện dưới mục **Chưa đặt lên cơ thể**.

**Thêm ghi nhận trong ứng dụng: sắp có.** Hiện chưa có màn hình để viết ghi nhận mới. Nếu bạn mô tả dấu hiệu khẩn cấp, thông báo gọi 115 hiện trước tiên.

## 8. Câu hỏi về hồ sơ
Ứng dụng không có màn hình hỏi đáp. Ứng dụng chỉ hiển thị những gì hồ sơ của bạn ghi, và không đưa ra chẩn đoán, liều dùng hay tiên lượng (BR-042). Với câu hỏi về bệnh, thuốc hoặc diễn tiến, hãy hỏi bác sĩ. <!-- claims-ok -->

## 9. Chia sẻ với bác sĩ và dừng chia sẻ
Mở **Chia sẻ với bác sĩ** của hồ sơ. Đây là **chia sẻ có thời hạn**.
1. Nhập mã người dùng của người nhận. Họ phải có tài khoản MediLens và đưa mã cho bạn.
2. Chọn thời hạn: **1 giờ**, **1 ngày**, **3 ngày** hoặc **7 ngày** (tối đa). Quyền xem tự động hết hạn.
3. Chọn **Tạo chia sẻ**. Nội dung chia sẻ: các mục đã xác nhận, chỉ xem.
4. Ở **Các chia sẻ của bạn**, mỗi chia sẻ có trạng thái *Đang hiệu lực*, *Đã hết hạn* hoặc *Đã thu hồi* và thời gian còn lại.
5. Muốn dừng sớm, chọn **Thu hồi** rồi **Có, thu hồi**. Quyền xem kết thúc ngay.

Người nhận thấy biểu ngữ "chỉ xem", không sửa hay tải xuống được, và thấy hình mờ chứa mã của họ, mã chia sẻ và thời điểm hết hạn. Khi chia sẻ kết thúc họ thấy **Quyền xem đã kết thúc**.
*[Ảnh giữ chỗ: trang chia sẻ với một chia sẻ đang hiệu lực. Ảnh thứ hai: màn hình bác sĩ xem có hình mờ.]*

## 10. Rút lại sự đồng ý
Sử dụng MediLens với dữ liệu sức khỏe cần **sự đồng ý** của bạn. Bạn có thể rút lại hoặc đồng ý lại bất cứ lúc nào tại **Cài đặt > Quyền riêng tư**, trong mục **Lựa chọn của bạn**. Mỗi lựa chọn hiện **Đã đồng ý** hoặc **Chưa đồng ý**. Chọn **Rút lại** để rút, hoặc **Đồng ý lại** để đồng ý lại.

Khi rút lại, ứng dụng hiển thị điều sẽ xảy ra:
- *Xử lý hồ sơ sức khỏe để cung cấp MediLens*: ngừng nhận tải lên mới. Dữ liệu đã có được giữ cho đến khi bạn xóa, và bạn vẫn tải xuống được.
- *Xử lý bằng AI và ở nước ngoài*: MediLens ngừng gửi dữ liệu của bạn tới AI, nên tải lên mới sẽ dừng cho đến khi bạn đồng ý lại.
- *Tặng bản đã khử định danh để cải thiện mô hình*: dữ liệu của bạn không được đưa vào các phiên bản bộ dữ liệu tạo sau đó.
- *Phân tích sử dụng sản phẩm*: ngừng thu thập số liệu mới.

## 11. Tải xuống hoặc xóa dữ liệu của bạn
Cả hai việc đều nằm trong **Cài đặt > Quyền riêng tư**.
- **Tải xuống dữ liệu của tôi:** chọn **Tải xuống dữ liệu của tôi** để nhận một bản sao dữ liệu MediLens đang giữ về bạn, dưới dạng tệp.
- **Xóa tài khoản của tôi:** **không thể hoàn tác**. Tài khoản và dữ liệu gắn với tài khoản sẽ bị xóa ngay. Để xác nhận, nhập đúng `DELETE MY ACCOUNT` (viết hoa) vào ô **Nhập DELETE MY ACCOUNT để xác nhận**, rồi chọn **Xóa tài khoản của tôi**. Nút chỉ bật khi cụm từ khớp chính xác. Sau khi xóa, bạn được đăng xuất. Hãy giữ bản sao của những tài liệu bạn cần trước khi xóa.

## 12. Quyền riêng tư
- Hồ sơ của bạn là dữ liệu sức khỏe. Chỉ bạn xem được, trừ khi bạn chia sẻ.
- Chụp ảnh ở nơi riêng tư và che thông tin của người khác.
- Chỉ tải lên hồ sơ bạn được phép chia sẻ.
- Chia sẻ chỉ để xem, có thời hạn và có thể thu hồi.
- Thông tin cá nhân được loại bỏ trước khi văn bản được gửi tới dịch vụ AI.

## Trợ giúp nhanh
| Vấn đề | Cách xử lý |
| --- | --- |
| "Mình thử chụp lại nhé" | Làm theo gợi ý và chụp lại |
| Tải lên bị dừng | Chọn **Thử lại** |
| Chưa xác nhận được hồ sơ | Kiểm tra các mục được liệt kê là còn cần kiểm tra |
| Hồ sơ chia sẻ báo hết quyền xem | Nhờ chủ hồ sơ tạo chia sẻ mới |
| Muốn tải xuống hoặc xóa dữ liệu | Vào Cài đặt > Quyền riêng tư (xem mục 11) |
| Thông tin trong hồ sơ có vẻ sai | Kiểm tra trang gốc, sửa mục đó, và liên hệ đội chăm sóc (xem [Câu hỏi thường gặp](faq.vi.md)) |
