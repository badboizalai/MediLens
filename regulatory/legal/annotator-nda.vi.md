# Thỏa thuận bảo mật và cộng tác gán nhãn (mẫu) - VI

> **BẢN NHÁP - cần pháp chế/DPO duyệt (DRAFT - legal/DPO review required).** Do agent AI soạn. Đây không phải tư vấn pháp lý và chưa được phê duyệt. Không ký và không dùng với người gán nhãn nào cho đến khi luật sư và DPO (người thật) duyệt và chấp thuận. Phiên bản `annotator-nda-v0.1-draft`. Bản tiếng Anh: [annotator-nda.en.md](annotator-nda.en.md); hai bản phải có cùng nội dung, nếu khác nhau thì bản tiếng Việt được ưu tiên <!-- pháp chế xác nhận -->. Liên quan: [Hướng dẫn gán nhãn v1](../../data/annotation-guide.md), [DPIA v1](../privacy/DPIA-v1.md). Căn cứ cần xác minh: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, Nghị định 356/2025, Bộ luật Dân sự 2015, Bộ luật Lao động 2019 (nếu quan hệ là lao động thay vì hợp đồng dịch vụ) <!-- pháp chế xác nhận -->.

Phần cần điền nằm trong `<ngoặc nhọn>`. Việc tuyển dụng và ký kết do người thật thực hiện.

## 1. Các bên
- **Công ty**: `<tên pháp lý>`, `<địa chỉ>`, `<mã số thuế>`, đại diện bởi `<họ tên, chức vụ>` ("MediLens").
- **Người gán nhãn**: `<họ tên>`, `<số CCCD/hộ chiếu>`, `<địa chỉ>`, `<e-mail>` ("bạn").
- Hình thức: `<hợp đồng dịch vụ | lao động bán thời gian>`. Ngày bắt đầu: `<ngày>`.

## 2. Công việc
Bạn gán nhãn các trang hồ sơ y tế (loại trang, trường thông tin được trích xuất, mã, vùng cơ thể) theo Hướng dẫn gán nhãn hiện hành. Công việc là **chép lại đúng những gì hồ sơ ghi**. Bạn không được yêu cầu, và không được thêm, bất kỳ chẩn đoán, liều dùng, điều trị hay tiên lượng nào. MediLens không phải dịch vụ y tế, và thỏa thuận này không tạo ra quan hệ thầy thuốc - người bệnh nào. <!-- claims-ok -->

## 3. Thù lao (minh bạch)
| Hạng mục | Mức | Ghi chú |
| --- | --- | --- |
| Theo mục đã gán nhãn | `<số tiền> VND / mục` | một mục = một trang được gán nhãn theo hướng dẫn |
| Hoặc theo giờ | `<số tiền> VND / giờ` | cách tính áp dụng: `<theo mục | theo giờ>` |
| Hiệu chuẩn và đào tạo | `<số tiền> VND / giờ` | có trả tiền; gồm bộ hiệu chuẩn 20 mục |
| Phân xử và gán nhãn lại theo yêu cầu của MediLens | `<số tiền> VND / giờ` | trả theo mức giờ |
| Thời gian dự kiến mỗi mục (ước tính, không phải chỉ tiêu) | `<phút>` | xem lại sau đợt thí điểm |

- Thanh toán mỗi `<kỳ>` bằng chuyển khoản, trong vòng `<n>` ngày sau khi bảng chấm công hoặc số mục được xác nhận. Bạn có thể xem số mục và kết quả kiểm tra của mình bất cứ lúc nào.
- Thuế thu nhập cá nhân do `<MediLens khấu trừ | bạn tự kê khai>` theo pháp luật Việt Nam <!-- pháp chế xác nhận -->.
- Thù lao không bao giờ bị giảm vì mục được gán nhãn kép, bị tranh chấp hay phải phân xử. Mục bị trả lại vì không theo hướng dẫn thì `<vẫn được trả | được gán nhãn lại không trả thêm>`; quy tắc này như nhau cho mọi người gán nhãn.
- Không có bài kiểm tra không trả tiền, và thù lao không gắn với việc đồng ý với người gán nhãn khác.

## 4. Bảo mật
"Thông tin bảo mật" là mọi hồ sơ, hình ảnh, nhãn, hướng dẫn, công cụ, thông tin đăng nhập và thông tin không công khai về MediLens mà bạn nhận hoặc tạo ra trong công việc này, dù là dữ liệu tổng hợp, đã khử định danh hay loại khác.
- Bạn chỉ dùng thông tin này để làm công việc ở mục 2.
- Bạn không tiết lộ cho ai, trừ người được MediLens cho phép bằng văn bản.
- Nghĩa vụ này không áp dụng cho thông tin đã công khai mà không do lỗi của bạn, hoặc thông tin pháp luật buộc bạn phải cung cấp (khi đó, báo trước cho MediLens nếu pháp luật cho phép).

## 5. Xử lý dữ liệu
1. Chỉ làm việc trong công cụ gán nhãn của MediLens, bằng tài khoản cá nhân của bạn. Không dùng chung tài khoản hay mật khẩu.
2. Không sao chép dữ liệu ra ngoài: không chụp màn hình, không dùng thiết bị khác chụp ảnh màn hình, không tải xuống, không dán sang ứng dụng khác, công cụ AI, tin nhắn hay ghi chú.
3. Chỉ dùng thiết bị do MediLens cấp hoặc chấp thuận. Không dùng điện thoại hay máy tính cá nhân cho dữ liệu dự án.
4. Làm việc ở nơi riêng tư, người khác không nhìn thấy màn hình.
5. Báo mất thiết bị, nghi ngờ lộ dữ liệu, hoặc phát hiện thông tin định danh trông như thật trong dữ liệu cho `<liên hệ trưởng nhóm>` và DPO `<liên hệ DPO>` **ngay trong ngày**. Không sao chép hay mô tả thông tin định danh đó.
6. Hoàn thành khóa đào tạo về quyền riêng tư trước khi được cấp quyền truy cập, và học lại mỗi `<kỳ>`.

## 6. Không nhận dạng lại
Bạn không được tìm cách nhận dạng, liên lạc hay tìm hiểu bất cứ điều gì về người mà hồ sơ có thể liên quan, và không được liên kết dữ liệu với bất kỳ nguồn nào khác. Điều này áp dụng cả khi việc đó có vẻ dễ và cả sau khi thỏa thuận kết thúc.

## 7. Hoàn trả và hủy
Khi cộng tác kết thúc, hoặc sớm hơn nếu MediLens yêu cầu, bạn sẽ: (a) bị thu hồi quyền truy cập mọi công cụ; (b) hoàn trả thiết bị và tài liệu của MediLens; (c) hủy mọi bản sao mà bạn có thể đã vô tình giữ trái với các quy định này, và xác nhận bằng văn bản trong vòng `<n>` ngày rằng bạn không còn giữ bản sao nào.

## 8. Sở hữu trí tuệ
Nhãn, nhận xét, góp ý cho hướng dẫn và các sản phẩm khác bạn tạo ra trong công việc này thuộc về MediLens từ khi được tạo ra, trong phạm vi pháp luật cho phép; bạn chuyển giao cho MediLens mọi quyền có thể chuyển giao đối với chúng. Bạn giữ quyền nhân thân ở những nơi pháp luật không cho phép chuyển giao <!-- pháp chế xác nhận -->. Bạn có thể nói công khai rằng mình từng làm người gán nhãn cho MediLens, miễn là không chia sẻ Thông tin bảo mật.

## 9. Thời hạn và chấm dứt
- Thỏa thuận có hiệu lực từ `<ngày bắt đầu>` đến `<ngày kết thúc>`, trừ khi chấm dứt sớm hơn.
- Mỗi bên có thể chấm dứt bằng thông báo bằng văn bản trước `<n>` ngày. MediLens có thể chấm dứt ngay khi có vi phạm nghiêm trọng các mục 4–6.
- Công việc đã làm đến ngày chấm dứt được trả đủ.
- Các mục 4, 6, 7 và 8 tiếp tục có hiệu lực sau khi thỏa thuận kết thúc: bảo mật trong `<n>` năm, và không nhận dạng lại không có thời hạn.

## 10. Dữ liệu cá nhân của bạn
MediLens chỉ xử lý dữ liệu cá nhân của bạn (danh tính, liên hệ, tài khoản ngân hàng, nhật ký công việc, kết quả kiểm tra) để quản lý việc cộng tác, trả thù lao và thực hiện nghĩa vụ pháp lý, như mô tả tại `<liên kết thông báo quyền riêng tư cho người gán nhãn>`. Bạn có các quyền theo Luật 91/2025/QH15. Liên hệ DPO: `<liên hệ DPO>`.

## 11. Vi phạm
Vi phạm các mục 4–6 có thể dẫn đến chấm dứt cộng tác và trách nhiệm theo pháp luật Việt Nam. Vi phạm liên quan đến dữ liệu cá nhân sẽ được xử lý theo quy trình sự cố của MediLens, có thể gồm thông báo cho cơ quan có thẩm quyền <!-- pháp chế xác nhận câu chữ về trách nhiệm và thông báo -->.

## 12. Luật áp dụng và tranh chấp
Áp dụng pháp luật Việt Nam. Các bên trước hết thương lượng; nếu không thành, `<tòa án | trọng tài>` tại `<thành phố>` giải quyết.

## Chữ ký
| MediLens | Người gán nhãn |
| --- | --- |
| `<họ tên, chức vụ>` | `<họ tên>` |
| Chữ ký: ________ Ngày: ________ | Chữ ký: ________ Ngày: ________ |
