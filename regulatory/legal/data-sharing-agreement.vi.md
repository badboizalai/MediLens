# Mẫu Thỏa thuận chia sẻ dữ liệu (DSA) - bệnh viện/phòng khám đối tác cho MediLens - VI

> **BẢN NHÁP — không phải tư vấn pháp lý; DPO/pháp chế phải xem xét.** Do agent AI soạn (nhiệm vụ S20-T192); chưa được phê duyệt, chưa ký. Không gửi cho đối tác hay dùng với dữ liệu thật cho đến khi DPO và luật sư (người thật) đã xem xét và điều chỉnh. Phiên bản `dsa-template-v0.1-draft`. Bản tiếng Anh: [data-sharing-agreement.en.md](data-sharing-agreement.en.md). Liên quan: [OTIA](../privacy/OTIA.md), [DPIA v1](../privacy/DPIA-v1.md), [danh mục dữ liệu](../privacy/data-inventory.md), [kế hoạch hợp tác dữ liệu](../../data/partnership-plan.md), cổng [G1-D](../../docs/gates/G1-D.md). Căn cứ cần xác minh: Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 (Luật BVDLCN) và Nghị định 356/2025. Nếu hai bản ngôn ngữ khác nhau, bản `<ngôn ngữ ưu tiên - pháp chế quyết định>` được áp dụng.

Chỗ cần điền được viết `<như thế này>`. Pháp chế phải điền mọi chỗ trống hoặc bỏ điều khoản đó trước khi ký.

## 1. Các bên và đầu mối liên hệ
- **Bên cung cấp dữ liệu ("Đối tác"):** `<tên pháp lý của đối tác>`, `<địa chỉ>`, số đăng ký/giấy phép `<...>`, đại diện bởi `<chức danh>`. Đầu mối bảo vệ dữ liệu: `<vai trò, email>`.
- **Bên nhận dữ liệu ("MediLens"):** `<pháp nhân MediLens>`, `<địa chỉ>`, đại diện bởi `<chức danh>`. DPO: `<vai trò, email>`.
- Mỗi bên chỉ định một đầu mối vận hành và một đầu mối bảo mật/sự cố tại Phụ lục C.

## 2. Định nghĩa
- **Dữ liệu cá nhân, dữ liệu cá nhân nhạy cảm, dữ liệu sức khỏe:** theo định nghĩa của Luật BVDLCN và Nghị định 356/2025.
- **Định danh trực tiếp:** họ tên, số CCCD/CMND, số thẻ bảo hiểm y tế, mã bệnh nhân/số hồ sơ tại cơ sở, số điện thoại, email, địa chỉ đầy đủ, chữ ký, ảnh khuôn mặt và mọi mục khác liệt kê tại Phụ lục B.
- **Dữ liệu đã khử định danh:** dữ liệu đã loại bỏ toàn bộ định danh trực tiếp và đã khái quát hóa định danh gián tiếp theo chuẩn tại Phụ lục B, được xác minh bằng kiểm tra mẫu tại điều 5.
- **Kết quả phái sinh:** nhãn, thống kê, kết quả đánh giá và trọng số mô hình do MediLens tạo ra từ dữ liệu đã khử định danh.

## 3. Giới hạn mục đích
3.1 MediLens **chỉ** được dùng dữ liệu cho: `<mục đích, ví dụ đánh giá và cải thiện mô hình đọc tài liệu, trích xuất thông tin và gắn vùng cơ thể của ứng dụng MediLens>` ("Mục đích được phép").
3.2 Các việc bị cấm: tái định danh (điều 8); bán, cấp phép hoặc tiết lộ dữ liệu cho bên thứ ba; quảng cáo hoặc lập hồ sơ cá nhân; ra bất kỳ quyết định nào về một cá nhân; dùng để đưa lời khuyên y tế cho bất kỳ ai; mọi mục đích không nêu tại 3.1.
3.3 Mục đích mới cần phụ lục sửa đổi bằng văn bản, phê duyệt đạo đức mới hoặc cập nhật (điều 4) và, khi luật yêu cầu, cập nhật DPIA/OTIA.

## 4. Căn cứ pháp lý và phê duyệt của hội đồng đạo đức
4.1 Đối tác bảo đảm có căn cứ hợp pháp theo Luật BVDLCN và Nghị định 356/2025 để cung cấp dữ liệu cho Mục đích được phép (ví dụ: sự đồng ý rõ ràng của chủ thể dữ liệu, hoặc căn cứ khác được luật sư của Đối tác xác nhận bằng văn bản), và ghi căn cứ này vào Phụ lục A.
4.2 **Không chuyển bất kỳ dữ liệu nào cho đến khi Đối tác cung cấp cho MediLens số tham chiếu phê duyệt hoặc văn bản miễn trừ của hội đồng đạo đức (IRB)**, và hoàn thành danh mục kiểm tra tại điều 15. MediLens ghi số tham chiếu vào Phụ lục A và Thẻ bộ dữ liệu (Dataset Card).
4.3 Các điều kiện do hội đồng đạo đức đặt ra ràng buộc cả hai bên và được chép vào Phụ lục A. Nếu phê duyệt hết hạn, bị đình chỉ hoặc bị thu hồi, việc chuyển dữ liệu phải dừng ngay và điều 9.2 áp dụng cho dữ liệu đã nhận.

## 5. Mô tả dữ liệu và khử định danh trước khi chuyển
5.1 Phạm vi, khối lượng, giai đoạn, định dạng và các trường dữ liệu: Phụ lục A. Chỉ đưa vào các trường tối thiểu cần cho Mục đích được phép.
5.2 **Việc khử định danh được thực hiện tại Đối tác, trước khi chuyển. Không định danh trực tiếp nào rời khỏi hệ thống của Đối tác.** Đối tác áp dụng chuẩn tại Phụ lục B (xóa hoặc che định danh trực tiếp trong trường có cấu trúc, văn bản tự do và ảnh trang; làm thô ngày tháng; khái quát hóa giá trị hiếm; thay số hồ sơ bằng mã ngẫu nhiên).
5.3 Đối tác giữ khóa liên kết giữa mã và bệnh nhân (nếu có) trong hệ thống của mình và không bao giờ giao cho MediLens.
5.4 Xác minh: trước khi chấp nhận mỗi lô, MediLens kiểm tra một mẫu `<n % hoặc n hồ sơ>` để tìm định danh còn sót. Nếu phát hiện bất kỳ định danh trực tiếp nào, toàn bộ lô bị từ chối, cách ly, xóa theo điều 9.2 và Đối tác được thông báo trong `<n>` ngày làm việc; Đối tác xử lý lại lô đó.
5.5 Dữ liệu nhận được vi phạm điều 5.2 được xử lý như một sự cố dữ liệu cá nhân (điều 10).

## 6. Chuyển dữ liệu, xử lý ở nước ngoài và lưu trú dữ liệu
6.1 Phương thức chuyển: `<SFTP mã hóa / tải lên bằng đường dẫn ký trước vào bucket mã hóa / khác>`, mã hóa khi truyền (TLS 1.2 trở lên) và khi lưu trữ; không dùng email hay thiết bị lưu trữ di động.
6.2 Nơi xử lý: `<nhà cung cấp đám mây, vùng - dự kiến: AWS ap-southeast-1 (Singapore)>`. Đây là xử lý ngoài lãnh thổ Việt Nam; MediLens duy trì hồ sơ đánh giá tác động chuyển dữ liệu ra nước ngoài ([OTIA](../privacy/OTIA.md)) bao gồm dữ liệu này và nộp cho cơ quan có thẩm quyền trong vòng 60 ngày kể từ khi bắt đầu chuyển, theo Luật BVDLCN và Nghị định 356/2025. Đối tác tự lập OTIA của mình nếu luật đặt nghĩa vụ đó cho Đối tác.
6.3 Lưu trú dữ liệu: `<dữ liệu phải ở lại Việt Nam, ví dụ không có / các loại cụ thể>`. MediLens không chuyển dữ liệu sang quốc gia khác hay bên xử lý phụ khác nếu chưa có đồng ý trước bằng văn bản của Đối tác và OTIA cập nhật.
6.4 Bên xử lý phụ (đám mây, công cụ gán nhãn): liệt kê tại Phụ lục C; MediLens chịu trách nhiệm về họ. Nhà cung cấp mô hình AI mà MediLens dùng không được huấn luyện mô hình của họ trên dữ liệu này.

## 7. Biện pháp bảo mật
MediLens áp dụng tối thiểu: mã hóa khi lưu trữ (khóa do KMS quản lý) và khi truyền; quyền truy cập theo vai trò, giới hạn cho nhân sự có tên tại Phụ lục C và đã ký cam kết bảo mật; MFA; ghi nhật ký truy cập, lưu `<n>` tháng; lưu trữ tách biệt với dữ liệu người dùng của hệ thống vận hành; không sao chép vào thiết bị cá nhân; người gán nhãn chỉ thấy dữ liệu đã khử định danh, theo NDA; rà soát quyền truy cập mỗi `<n>` tháng. Chi tiết: `<bộ bằng chứng bảo mật của MediLens - đường dẫn>`. Đối tác bảo mật dữ liệu cho đến thời điểm chuyển.

## 8. Không tái định danh
MediLens không tìm cách tái định danh bất kỳ cá nhân nào, không kết hợp dữ liệu với dữ liệu khác để làm việc đó và không liên hệ với bất kỳ chủ thể dữ liệu nào. Nếu MediLens nhận thấy có thể nhận diện một người, MediLens dừng xử lý hồ sơ đó, thông báo cho Đối tác trong `<n>` ngày làm việc và xóa hoặc trả lại hồ sơ theo chỉ dẫn của Đối tác.

## 9. Thời hạn lưu giữ, trả lại và xóa
9.1 MediLens chỉ giữ dữ liệu trong `<thời hạn lưu giữ>` hoặc đến khi Mục đích được phép kết thúc, tùy điều kiện nào đến trước.
9.2 Khi hết thời hạn, khi chấm dứt, hoặc khi Đối tác yêu cầu bằng văn bản, MediLens trả lại hoặc xóa (theo lựa chọn của Đối tác) toàn bộ dữ liệu và bản sao, kể cả bản sao lưu trong vòng `<n>` ngày theo chu kỳ xoay vòng thông thường, và cấp **giấy xác nhận đã xóa** do DPO ký trong vòng `<n>` ngày.
9.3 Kết quả phái sinh không chứa dữ liệu của Đối tác ở mức từng hồ sơ (ví dụ chỉ số tổng hợp, trọng số mô hình) có thể được giữ lại, trừ khi Phụ lục A quy định khác. `<pháp chế xác nhận cách xử lý trọng số mô hình>`.

## 10. Thông báo sự cố
10.1 Mỗi bên thông báo cho bên kia về mọi sự cố dữ liệu cá nhân thực tế hoặc nghi ngờ liên quan đến dữ liệu **không chậm trễ và trong mọi trường hợp trong vòng `<24>` giờ** kể từ khi biết, để bên kiểm soát kịp thông báo **trong 72 giờ** cho cơ quan có thẩm quyền (`<tên cơ quan - DPO xác nhận>`) theo Luật 91/2025/QH15 và Nghị định 356/2025.
10.2 Thông báo gồm: sự việc, dữ liệu và số hồ sơ bị ảnh hưởng, thời điểm phát hiện, biện pháp đã thực hiện, người liên hệ. Hai bên phối hợp điều tra, khắc phục và thông báo cho chủ thể dữ liệu nếu cần.
10.3 `<Bên nào nộp thông báo cho cơ quan có thẩm quyền - pháp chế quyết định theo vai trò bên kiểm soát/bên xử lý>`.

## 11. Quyền kiểm tra
11.1 Đối tác (hoặc kiểm toán viên độc lập có cam kết bảo mật) được kiểm tra việc tuân thủ thỏa thuận này của MediLens mỗi `<12 tháng>` một lần, báo trước `<30>` ngày, và bất kỳ lúc nào sau một sự cố.
11.2 Theo yêu cầu, MediLens cung cấp: nhật ký truy cập dữ liệu, danh sách người có quyền truy cập hiện hành, Thẻ bộ dữ liệu, kết quả kiểm tra mẫu và giấy xác nhận đã xóa.
11.3 MediLens báo cáo bằng văn bản mỗi `<6 tháng>` về việc sử dụng dữ liệu và các sự cố (nếu có).

## 12. Công bố và ghi nhận
12.1 Mọi công bố hoặc phát biểu công khai có dùng dữ liệu hay kết quả chỉ trình bày kết quả tổng hợp, đã khử định danh; không có dữ liệu, ảnh hay trích dẫn ở mức cá nhân.
12.2 MediLens gửi bản thảo cho Đối tác `<30>` ngày trước khi nộp; Đối tác có thể yêu cầu bỏ mọi nội dung có thể nhận diện một người hoặc thông tin mật của Đối tác, nhưng ngoài ra không được ngăn việc công bố kết quả.
12.3 Ghi nhận: `<nội dung lời cảm ơn đã thống nhất>`. Không bên nào dùng tên hay logo của bên kia để tiếp thị nếu chưa có đồng ý bằng văn bản.

## 13. Thời hạn và chấm dứt
13.1 Thời hạn: từ ngày ký đến `<ngày>`, trừ khi chấm dứt sớm hơn.
13.2 Mỗi bên có thể chấm dứt bằng thông báo bằng văn bản trước `<60>` ngày. Mỗi bên có thể chấm dứt ngay khi có vi phạm nghiêm trọng (gồm vi phạm điều 5.2, 8 hoặc 10) không được khắc phục trong `<10>` ngày, hoặc khi phê duyệt đạo đức hay căn cứ pháp lý chấm dứt.
13.3 Khi chấm dứt, điều 9.2 được áp dụng. Các điều 7, 8, 9, 10, 11 và 12 tiếp tục hiệu lực đến khi việc xóa được xác nhận; nghĩa vụ bảo mật tiếp tục `<n>` năm.

## 14. Sở hữu trí tuệ, trách nhiệm, luật áp dụng
14.1 Đối tác giữ mọi quyền đối với dữ liệu gốc. Quyền sở hữu kết quả phái sinh: `<pháp chế quyết định>`.
14.2 Trách nhiệm và bồi thường: `<pháp chế soạn>`.
14.3 Luật áp dụng: pháp luật Việt Nam. Giải quyết tranh chấp: `<thương lượng, sau đó tòa án/trọng tài - pháp chế quyết định>`.

## 15. Danh mục kiểm tra yêu cầu đạo đức (trước mọi lần chuyển)
Đối tác cung cấp, DPO và Người phụ trách dữ liệu (Data Curator) của MediLens kiểm tra đủ các mục. Việc chuyển bị chặn cho đến khi mọi mục được đánh dấu.
- [ ] Tên hội đồng đạo đức và cơ sở chủ quản.
- [ ] Số tham chiếu và ngày của quyết định phê duyệt hoặc miễn trừ; bản sao quyết định đính kèm Phụ lục A.
- [ ] Phạm vi được duyệt khớp với điều 3.1 và Phụ lục A (mục đích, trường dữ liệu, giai đoạn, khối lượng).
- [ ] Thời hạn hiệu lực được nêu; ghi ngày hết hạn; có người phụ trách gia hạn.
- [ ] Nêu rõ tình trạng đồng ý: đã có sự đồng ý, hoặc được miễn trừ đồng ý và lý do.
- [ ] Các điều kiện của hội đồng (nếu có) đã chép vào Phụ lục A.
- [ ] Việc xử lý ở nước ngoài (điều 6) đã được trình bày và hội đồng chấp nhận.
- [ ] Đã ghi căn cứ pháp lý của Đối tác theo Luật BVDLCN/Nghị định 356/2025 (điều 4.1).
- [ ] Đã thống nhất chuẩn khử định danh (Phụ lục B) và một lô thử đã đạt kiểm tra mẫu (điều 5.4).
- [ ] DPIA và OTIA của MediLens đã cập nhật cho dữ liệu này; DSA đã được hai bên ký.

## Phụ lục (hoàn thiện cho từng đối tác)
- **Phụ lục A** - Mô tả dữ liệu (phạm vi, trường, khối lượng, giai đoạn, định dạng), căn cứ pháp lý, số tham chiếu và điều kiện của hội đồng đạo đức, điều khoản về kết quả phái sinh.
- **Phụ lục B** - Chuẩn khử định danh: danh sách định danh, cách che trong văn bản và ảnh, quy tắc ngày tháng và giá trị hiếm, cỡ mẫu kiểm tra và tiêu chí đạt.
- **Phụ lục C** - Đầu mối liên hệ, danh sách người có quyền truy cập, bên xử lý phụ và nơi đặt.

## Chữ ký
| Bên | Họ tên | Chức danh | Ngày | Chữ ký |
| --- | --- | --- | --- | --- |
| Đối tác | `<...>` | `<...>` | `<...>` | |
| MediLens | `<...>` | `<...>` | `<...>` | |
