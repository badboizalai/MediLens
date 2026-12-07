# Knowledge base v2: v1.5 and CT articles (VI / EN)

Owner: medilens-support-success. Medical wording: CSO review before publishing. Privacy wording: DPO review before publishing. Routing: [safety-feedback-triage.md](safety-feedback-triage.md), [macros.md](macros.md). Scripts for agents: [ct-support-scripts.md](ct-support-scripts.md).
Status: DRAFT. Items in `[brackets]` are placeholders the owner confirms before publishing.
Rule for every article: MediLens explains and illustrates your record. It does not make medical judgements, recommend treatment or doses, or forecast outcomes (BR-042).

---

## KB-01 Digital import: PDF, Word and FHIR files (v1.5)

**VI.** Bạn có thể tải lên PDF có lớp chữ, file Word (.docx) và file FHIR R4 JSON (.json). MediLens đọc chữ trong file trực tiếp, nên không cần chụp lại. Giới hạn: 20 MB mỗi file, FHIR JSON tối đa 5 MB và 1.000 mục, PDF tối đa 50 trang, tối đa 30 file mỗi lần tải. Ảnh trong file Word không được đọc. Chi tiết: [hướng dẫn nhập file](../user-guide/digital-import.vi.md).

**EN.** You can upload PDFs with a text layer, Word files (.docx) and FHIR R4 JSON (.json). MediLens reads the text directly, so you do not need to photograph the page. Limits: 20 MB per file; FHIR JSON up to 5 MB and 1,000 entries; PDFs up to 50 pages; up to 30 files per upload. Pictures inside Word files are not read. See the [digital import guide](../user-guide/digital-import.en.md).

**Q: My scanned PDF was read like a photo. Is that a problem?** VI: Đây là bình thường. PDF scan là ảnh của trang, nên được đọc như ảnh chụp. Hãy kiểm tra lại từng mục ở màn Xem lại. EN: This is expected. A scanned PDF is a picture of a page, so it is read like a photo. Check each item on the Review screen.

## KB-02 Data donation (opt-in, v1.5)

**VI.** Sau khi bạn xác nhận kết quả, MediLens có thể hỏi bạn có muốn đóng góp hồ sơ đã khử nhận dạng để cải thiện MediLens hay không. Đây là lựa chọn riêng, tách khỏi việc dùng ứng dụng. Nếu không đồng ý, bạn vẫn dùng đầy đủ tính năng. Bạn có thể rút lại sự đồng ý trong Cài đặt > Quyền riêng tư. Dữ liệu đã đóng góp chỉ được dùng trong các phiên bản tập dữ liệu tạo sau ngày bạn đồng ý; [VERIFY: DPO xác nhận hiệu lực khi rút lại đối với bản đã dùng].

**EN.** After you confirm your results, MediLens may ask whether you want to donate your de-identified record to improve MediLens. This is a separate choice from using the app. If you say no, you keep every feature. You can withdraw your consent in Settings > Privacy. Donated data is used only in dataset versions created after the date you agreed; [VERIFY: DPO to confirm the effect of withdrawal on versions already used].

**Q: Does donating mean a doctor will see my record?** VI: Không. Hồ sơ đóng góp được khử nhận dạng tự động và được kiểm tra mẫu. EN: No. Donated records are de-identified automatically and spot-checked.

## KB-03 Unit selector (v1.5)

**VI.** Trên màn xem 3D và 2D, bạn chọn Unit (nhóm cơ quan hoặc chuyên khoa, ví dụ răng, tim, ung bướu) để xem vùng liên quan. Chọn Unit chỉ thay đổi cách xem, dùng cùng với lời khuyên của bác sĩ.

**EN.** On the 3D and 2D views, choose a Unit (an organ group or specialty, for example teeth, heart or oncology) to see the related regions. Choosing a Unit only changes what you look at; use it alongside your doctor's advice.

**Q: I cannot see the Unit I need.** VI: Không phải Unit nào cũng có sẵn cho mọi hồ sơ. Hãy thử Unit chung hoặc báo cho chúng tôi qua biểu mẫu hỗ trợ. EN: Not every Unit is available for every record. Try the general view or tell us through the support form.

## KB-04 Upload a CT series as a ZIP (v2)

**VI.** Bạn có thể tải lên một chuỗi ảnh CT dạng DICOM, đóng trong một file ZIP. Đóng gói như sau: chỉ đưa các file của một lần chụp vào ZIP, không lồng ZIP trong ZIP, không đặt mật khẩu cho file ZIP. Giới hạn: 1 GB file ZIP, 5.000 file, mỗi file không quá 256 MB, tổng nội dung không quá 4 GB. MediLens xóa chữ có thể nhận dạng trong ảnh trước khi lưu. Nếu ảnh có chữ in trên hình, file có thể bị từ chối. Xem lý do ở KB-05.

**EN.** You can upload a CT series in DICOM format, packed in one ZIP file. Pack it like this: include only the files from one scan, do not nest a ZIP inside a ZIP, and do not password-protect the ZIP. Limits: 1 GB ZIP file, 5,000 files, each file up to 256 MB, total content up to 4 GB. MediLens removes identifying text before storing the images. If the images have text burned into the picture, the upload can be rejected. See KB-05 for the reasons.

**Q: Why is CT upload only a ZIP?** VI: Một chuỗi CT gồm nhiều file nhỏ, ZIP giữ chúng gọn trong một lần tải. EN: A CT series is many small files; a ZIP keeps them together in one upload.

## KB-05 Why was my CT upload rejected?

Find your message's code below. Each code is a stable reason; the support team can look it up by the code without seeing your images.

| Code | VI: nghĩa là | EN: what it means | What to do |
|---|---|---|---|
| `ct_disabled` | Tính năng CT chưa mở cho tài khoản của bạn | CT is not turned on for your account | Xem thông báo hoặc chờ đợt mở tiếp theo |
| `ct_zip_invalid` | File không phải ZIP hợp lệ | The file is not a valid ZIP | Đóng gói lại và tải lên lại |
| `ct_zip_too_large` | File ZIP vượt 1 GB | The ZIP is over 1 GB | Chỉ đưa một lần chụp vào ZIP |
| `ct_too_many_entries` | Hơn 5.000 file trong ZIP | More than 5,000 files | Chỉ đưa các file của một lần chụp |
| `ct_entry_too_large` | Một file trong ZIP vượt 256 MB | One file is over 256 MB | Kiểm tra lại file đã chọn |
| `ct_total_too_large` | Tổng nội dung vượt 4 GB | Total content is over 4 GB | Chia thành nhiều lần tải |
| `ct_zip_bomb` | Nén bất thường, có thể gây quá tải | Abnormal compression; may overload the system | Đóng gói lại bằng cách nén thông thường; nếu vẫn lỗi, báo hỗ trợ |
| `ct_size_mismatch` | Kích thước file không khớp mục lục ZIP | File size does not match the ZIP index | Tải lại; nếu vẫn lỗi, báo hỗ trợ |
| `ct_encrypted` | ZIP có mật khẩu | The ZIP is password-protected | Bỏ mật khẩu và đóng gói lại |
| `ct_nested_archive` | ZIP chứa ZIP hoặc nén khác | The ZIP contains another archive | Giải nén và đưa file DICOM vào trực tiếp |
| `ct_symlink` | ZIP chứa liên kết tắt | The ZIP contains a shortcut link | Đóng gói lại chỉ với file thường |
| `ct_unsafe_path` | Tên đường dẫn trong ZIP không an toàn | A file path inside the ZIP is unsafe | Đổi tên thư mục đơn giản rồi đóng gói lại |
| `ct_malware_detected` | Quét bảo mật phát hiện mối nguy | Security scan found a threat | Không thử lại với file này. Báo hỗ trợ (chuyển bảo mật) |
| `ct_malware_unscanned` | Chưa quét được file | The file could not be scanned | Tải lại sau ít phút; nếu vẫn lỗi, báo hỗ trợ |
| `CT_DISABLED` (khử nhận dạng) | Bước khử nhận dạng đang tắt | De-identification step is off | Chờ đợt mở tiếp theo |
| `BURNED_IN_YES` | Ảnh có chữ in trên hình | Text is burned into the image | Không thể dùng file này; liên hệ hỗ trợ |
| `BURNED_IN_UNKNOWN` | Chưa xác định được có chữ in hay không | Unknown whether text is burned in | Hỗ trợ kiểm tra thủ công |
| `SECONDARY_CAPTURE` | Ảnh là bản chụp lại từ màn hình | The image is a screen capture | Dùng file gốc từ máy chụp CT |
| `OCR_TEXT_FOUND` | Phát hiện chữ có thể nhận dạng trên ảnh | Readable text found on the image | Không tải lên file này; liên hệ hỗ trợ |
| `OCR_NOT_CHECKED` | Chưa kiểm tra được chữ trên ảnh | Text check did not run | Tải lại; nếu vẫn lỗi, báo hỗ trợ |

Note for agents: `ct_malware_*` and `OCR_TEXT_FOUND` / `BURNED_IN_*` are not user errors to argue with. Do not ask the user to send the images to support.

## KB-06 "Is this a diagnosis?" <!-- claims-ok -->

**VI.** Không. MediLens không đưa ra nhận định y khoa. Hình minh họa và phần giải thích chỉ giúp bạn xem lại những gì đã được ghi trong báo cáo của bác sĩ. Hãy hỏi bác sĩ đang theo dõi bạn để hiểu kết quả và quyết định điều trị.

**EN.** No. MediLens does not make medical judgements. The illustration and the explanation only help you review what your doctor has already written in the report. Ask the doctor who follows you to understand the result and decide on any treatment.

## KB-07 "The 3D model looks different from me"

**VI.** Mô hình 3D là hình minh họa gần đúng, dựng từ ảnh CT của bạn và đã được đơn giản hóa để hiển thị nhanh trên trình duyệt. Hình có thể khác hình dáng thật về kích thước, góc nhìn và chi tiết nhỏ. Vị trí các phát hiện lấy từ báo cáo X quang đã có. Không dùng mô hình để đo kích thước hay đánh giá cơ quan. Nếu thấy vị trí hoặc màu không khớp với báo cáo, dùng nút báo lỗi (xem macro M3).

**EN.** The 3D model is an approximate illustration built from your CT images, simplified so it loads quickly in the browser. It can differ from your real body in size, viewing angle and fine detail. Finding positions come from the radiology report that already exists. Do not use the model to measure or judge an organ. If a position or colour does not match your report, use the report button (macro M3).

## KB-08 Delete my CT data

**VI.** Bạn có thể xóa toàn bộ dữ liệu CT của mình. Dữ liệu CT gồm file ZIP, ảnh DICOM đã xử lý, mô hình 3D dựng từ CT và bản sao lưu liên quan. Cách xóa: Cài đặt > Quyền riêng tư > Xóa tài khoản của tôi (xóa toàn bộ tài khoản) hoặc [VERIFY: đường dẫn xóa riêng cho CT chưa có trong ứng dụng; hiện nay dùng yêu cầu tới bộ phận quyền riêng tư]. Nếu bạn không thể đăng nhập, bộ phận quyền riêng tư sẽ xử lý thay bạn (xem macro M4). Xóa không thể hoàn tác. Bạn cũng có thể rút đồng ý đóng góp dữ liệu ở Cài đặt > Quyền riêng tư.

**EN.** You can delete all of your CT data. CT data includes the ZIP file, the processed DICOM images, the 3D model built from the CT, and related backups. To delete: Settings > Privacy > Delete my account (deletes the whole account), or [VERIFY: a CT-only delete path is not yet in the app; today use the privacy request]. If you cannot sign in, our privacy team handles the request for you (see macro M4). Deletion cannot be undone. You can also withdraw data-donation consent in Settings > Privacy.

[VERIFY: DPO and data engineer to confirm the backup retention period for CT deletion before publishing.]

## KB-09 Is my CT result shown correctly? (wrong position or colour)

**VI.** Nếu vùng, bên trái/phải, hoặc màu mức độ không khớp báo cáo, hãy báo qua biểu mẫu hỗ trợ và nói tên mục bạn thấy. Chúng tôi chuyển trường hợp này cho nhóm kiểm soát nội dung y khoa. Đừng dựa vào hình để quyết định sức khỏe; hãy hỏi bác sĩ.

**EN.** If a region, the left/right side, or a severity colour does not match your report, tell us through the support form and name the item you see. We pass this to the clinical content reviewer. Do not rely on the picture for health decisions; ask your doctor.
