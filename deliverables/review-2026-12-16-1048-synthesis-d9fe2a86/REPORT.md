# ERRATA · Điểm yếu qua hai vòng chấm cùng bản ngày 16/12/2026

**Kết luận của người tổng hợp.** Chứng cứ mạnh nhất cho thấy cùng một lựa chọn có thể nhận ba kết quả tùy task. Câu hỏi người đọc còn băn khoăn là liệu họ có gặp chênh lệch tương tự khi tự chạy đánh giá bằng câu trả lời do mô hình sinh ra. Nếu chỉ đầu tư thêm một thí nghiệm, nên ưu tiên câu hỏi này.

Cả sáu lượt cho 3/5, không ai cho 4. Cùng [PDF 34 trang](../mock-review-2026-12-16-astra-d9fe2a86/submitted.pdf) tại `ce8b47f`, SHA-256 bắt đầu bằng D9FE2A86. Đây là sáu lượt mô phỏng từ hai model với ba hồ sơ giống nhau. Mức đồng thuận có ích để chọn ưu tiên nhưng không đại diện cho sáu chuyên gia độc lập. Reviewer chỉ thấy văn bản trích và chú thích hình. Các nhận định dưới đây do người tổng hợp phân loại, không phải một lượt chấm mới.

**Tra cứu.** S1–S3 là [Sonnet R1](../mock-review-2026-12-16-sonnet-d9fe2a86/review-r1.md), [R2](../mock-review-2026-12-16-sonnet-d9fe2a86/review-r2.md), [R3](../mock-review-2026-12-16-sonnet-d9fe2a86/review-r3.md). A1–A3 là [Astra R1](../mock-review-2026-12-16-astra-d9fe2a86/review-r1.md), [R2](../mock-review-2026-12-16-astra-d9fe2a86/review-r2.md), [R3](../mock-review-2026-12-16-astra-d9fe2a86/review-r3.md). W chỉ điểm yếu, C chỉ lỗi có thể đối chiếu. Một ý có thể gồm nhiều nhận xét cần xử lý khác nhau.

## 1. Ý nên nhận và cách xử lý

| Chủ đề | Ai nêu | Phán quyết và hành động |
|---|---|---|
| Mức độ phổ biến của cơ chế | S1-W1, S3-W1, A1-W1 | **Đúng về giới hạn.** Redux là tình huống rõ nhất có hai trường đáp án, cùng dữ liệu nhưng hai grader đọc khác nhau. GSM8K thay bộ dữ liệu khi chấm lại, MMLU-Pro thay phiên bản. Giữ hai ví dụ để phân biệt cơ chế. Chỉ gọi đó là lặp lại phát hiện Redux nếu tìm được hai task khác thật sự dùng chung dữ liệu và chấm khác. §5.5–6.3. |
| Mức ảnh hưởng trong đánh giá thực tế | S1-W2, S2-W5, S3-W1, A1-W1, A2-W1, A3-W5 | **Ưu tiên cao nhất.** Hai panel 69 và 100 cùng kiểu dự đoán five-shot. Hai lượt EvalScope cùng 342 câu và năm khóa, cả hai model trúng cả năm khóa mới. Qwen bị giới hạn A–D. Nếu có thể, tái dựng một lượt độc lập đủ 5.700 câu với câu trả lời tự sinh, đầu ra thô, cách trích đáp án và tổng điểm. Nếu tự chạy, ghi rõ đây là thực nghiệm mới, không gán cho một đánh giá công khai. §4–5, B.1–B.4. |
| Độ lớn phụ thuộc nhóm model và môn | S1-W2, S2-W1, S2-W6 | **Đúng.** Mẫu 69 cho +1,37/+0,77 điểm phần trăm khi lọc/đổi đáp án. Trọng số đều cho 18 họ cho +1,02/+0,64. Panel 100 cho +1,03/+0,65. Bỏ virology cho +1,05/+0,42 ở panel 69. Chiều trung bình vẫn dương, độ lớn thay đổi. Ghi một mốc độ nhạy cạnh con số chính. §5.3, B.4. |
| Gộp thay khóa và nới đáp án | S2-W3, A2-W2 | **Đúng và sửa được ngay.** Chỉ thay 100 khóa có 65 model tăng, 4 giảm. Chỉ nới đáp án có 69 tăng. Gộp hai thao tác có 69 tăng. Trong 621 lượt tăng do nới đáp án có 149 từ bốn chú giải văn xuôi khiến grader chấp nhận mọi lựa chọn. Bỏ phần này mức tăng trung bình vẫn +0,7286. Ghi rõ đối tượng được đo là điểm do grader cấp. [Kiểm từ bảng](../mock-review-2026-12-16-astra-d9fe2a86/coordinator-checks.json), §5.2 và B.5. |
| Đảo hạng nhạy với quy ước | S1-W4, S2-W2, A2-W3 | **Đúng.** Có 8/2.346 cặp đảo ở phép đổi đáp án chính, còn 5 khi bỏ 10 đầu vào khác, 3 khi chọn cực đại cuối, 4 khi chia đều, 6 khi tắt fallback. Bốn cặp cùng đảo ở ba phép dùng cực đại đầu tiên gồm bản chính, bỏ lệch đầu vào và tắt fallback. Chưa biết giao với hai cách xử lý hòa khác. Nên cho biết biên điểm trước/sau, giữ đảo hạng là kết quả phụ. [Bốn cặp](../mock-review-2026-12-16-astra-d9fe2a86/cross-checks.json). |
| Phiên bản và trọng số | S1-W6, S2-W8, S3-W4, A1-W4 | **Đúng phần cần nói rõ.** EvalScope 1.9.0 khác bản audit ở ba trong 22.800 lượt thử, cho ròng 3.033 thay vì 3.004. Giới hạn khẳng định trùng byte trong 57 file audit đã băm. Hai log công khai không cho biết revision dữ liệu. Nêu bản và cách tổng hợp cạnh kết quả. Không cần biết ý định maintainer để mô tả hành vi đã quan sát. B.1, tr. 16–18. |
| Bản sao có cơ hội tiếp nhận | S1-W3, S2-W4, S3-W3, A1-W2, A2-W4 | **Đúng nếu dùng census để suy ra mức tiếp nhận.** Trong 47 Other, 27 thuộc lớp chú giải MMLU, 6 là bản huấn luyện GSM8K có tập test. Trong 14 còn lại, 12 có tệp sau bản cập nhật cụ thể, chỉ 5 là sửa lỗi, đều GSM8K. Nên giới thiệu mẫu bằng các nhóm này. Ngày tạo, số lượt tải và câu bị thiếu không chứng minh người duy trì biết hoặc bỏ qua đính chính. §6.1 và A. |
| Mẫu số, quan hệ cha–con và liên kết | S2-W4, S3-W6, A1-W6, A3-W4 | **Đúng.** 87 lượt khớp của ProX là ba ID kế thừa qua 29 cấu hình. Trong 47 Other, đặt khớp Arabic suy ra bằng embedding sang chưa rõ thì chỉ còn ba ID kế thừa. Không được suy ra không có bản nào khác đã sửa. Mười bản dịch cần ghép phức tạp và bốn bản thiếu neo không nằm trong mẫu. Nên tách ID, cấu hình, bản sao và số trường hợp chưa thể kiểm. §6.1, A, tr. 25–30. |
| Tính độc lập của bản vá dịch | S1-W5, S2-W7, S3-W2, A1-W5, A2-W5, A3-W1 | **Đúng với công cụ.** Tham chiếu dùng chung ID/vị trí và có thể bỏ sót đổi nghĩa. Khớp tham chiếu không ước lượng được độ an toàn ngữ nghĩa. Nếu chỉ cung cấp công cụ tìm ứng viên thì nói rõ giới hạn, hoãn ca mơ hồ. Đánh giá song ngữ mù là cần thiết nếu quảng bá khả năng tự vá an toàn. B.6, C. |
| Ngưỡng, ghi file và baseline | S3-W2, A3-W2, A3-W3 | **Đúng.** CLI mặc định chỉ báo cáo, nhưng dùng --fix có thể ghi cả REVIEW. Ngưỡng 0,62 từng cho phép xóa sai một dòng Hindi mà 0,65 từ chối. Tỷ lệ 7,1% là truy vấn vẫn bị nối khi đối ứng đã xóa. 21,2% thuộc ProX tiếng Pháp. Không dùng hai tỷ lệ này như xác suất một bản vá tự nhiên bị sai. Báo theo hành động, ngôn ngữ và ngưỡng nếu giữ tuyên bố triển khai. B.6, Bảng 17. |
| Tái lập và chi phí | S1-W8, S3-W5, A1-W3, A1-W6, A2-W6, A3-W4 | **Đúng một phần.** Bảng 18 đã chia ba mức. Cần chỉ rõ kết quả nào cộng lại từ bảng, kết quả nào dựng được từ nguồn công khai và chi phí mỗi bước. Năm lỗi số 0 cho thấy cần đi qua loader. So sánh mask với target đã nạp không cho thấy scorer phát hiện thêm năm lỗi. Probe A–D xác nhận hành vi thật, kể cả khi khớp target. §3.2, B.1, D. |
| Trọng tâm và cách đọc | S1-W7, S2-W9, S3-W5, A3-W6 | **Đúng.** Abstract đổi đơn vị nhiều lần. Thêm mẫu số cho phán quyết và nói rõ 76/18 thuộc lựa chọn EvalScope. Nêu rõ Other ngay Bảng 7. Giữ nhiều đóng góp gắn nhau qua truy vết, đo ảnh hưởng và quy trình tái lập. Cân nhắc rút số liệu công cụ sang tài liệu phát hành nếu không định bảo vệ nó như một phương pháp riêng. |

## 2. Những yêu cầu nên phản biện hoặc chỉ nhận có điều kiện

- **Phải có khoảng tin cậy mới được báo trung bình.** S2 coi đây là major, A2 đánh giá cao cách mô tả tập hữu hạn. Với tập dự đoán và đề cố định, số phán quyết đổi là số đếm xác định. Muốn suy rộng phải chỉ rõ tổng thể và cơ chế lấy mẫu. Bootstrap theo họ không tự sửa được sai lệch chọn mẫu. Vẫn nên báo mức nhạy và khoảng cách điểm của từng cặp.
- **Phải chứng minh đáp án mới đúng, hoặc một leaderboard thật đổi ngôi.** Đây là bằng chứng giá trị cho hai câu hỏi khác. Muốn nói mô hình trả lời đúng hơn cần thẩm định độc lập. Muốn nói thứ hạng công bố đã đảo cần tái dựng đúng lượt công bố. Hai yêu cầu ấy không phải điều kiện để chứng minh cùng lựa chọn được chấm khác. Cũng không đủ căn cứ gọi Lighteval là lỗi nếu chính sách chủ đích giữ khóa cũ.
- **Phải có khảo sát toàn cộng đồng hoặc trọng số lượt dùng.** Chỉ cần nếu muốn ước lượng tần suất ngoài thực tế. Lượt tải chứa cả mục đích huấn luyện. Với bài hiện tại nên tách nhóm đã biết task dùng và nhóm chỉ quan sát tệp. Việc chưa hỏi maintainer cản trở kết luận về ý định, không phủ nhận kết quả thực thi.
- **Qwen không liên quan đến đính chính.** Đúng là 166 câu giảm không thể gán riêng cho prompt hoặc đáp án. Nhưng khi giữ chính các lựa chọn EvalScope, thay quy tắc chấm cộng 76, trừ 18, ròng +58. Hai tác động ngược chiều cho thấy điểm cuối có thể che khuất tác động của grader. Nên giữ Bảng 6.
- **Không harness nào báo trọng số theo số câu.** Phụ lục B.1 ghi lm-eval và EvalScope đều có cách này. Lighteval lấy trung bình môn. Đặt cùng trọng số để cô lập thay đổi đáp án là hợp lý. Nếu mô tả điểm mặc định của từng task thì phải báo cách tổng hợp tương ứng.
- **Thiếu điểm dịch nên kết quả Redux tiếng Anh yếu.** Chưa có bằng chứng để mở rộng kết luận sang chấm bài đa ngôn ngữ. Tách câu hỏi này khỏi độ tin cậy của trace tiếng Anh. Các kiểm thử liên kết và việc chọn ngôn ngữ giữ lại có mục tiêu khác nhau.

## 3. Trả lời nhanh về 2.611 yêu cầu bản dịch

| Phương pháp | Khớp | Sai hàng theo tham chiếu | Sai lựa chọn | Chưa rõ | Bỏ qua |
|---|---:|---:|---:|---:|---:|
| ID/vị trí | 2.596 | 3 | 0 | 11 | 1 |
| Linter 0,65 | 2.335 | 3 | 1 | 10 | 262 |

Hai hàng cùng 2.611 yêu cầu. Trong 276 yêu cầu linter không được ghi nhận là khớp, 262 là bỏ qua. Không thể gọi 276 là số lỗi. Phần chênh cần trình bày trước tiên là độ phủ. Hai hàng đều dùng tham chiếu tự động, không chứng minh an toàn về nghĩa. [Số liệu đối chiếu](../mock-review-2026-12-16-astra-d9fe2a86/cross-checks.json).

## 4. Đối chiếu 27 cờ cụ thể

| Cờ | Phán quyết | Căn cứ |
|---|---|---|
| A1-C1 | Sửa | Phụ lục C hứa chỉ rõ năm bản phụ thuộc embedding. Bảng 13 có chín dòng dịch ghi cascade. Đánh dấu năm dòng hoặc trỏ Hình 4. |
| A2-C1 | Giải thích | 9.614 bản ghi hiện hành cộng bốn yêu cầu MMLU đã rút thành 9.618 trong gói. Không đổi tổng. |
| S1-C8, S3-C2 | Sửa | Historical vote IDs thiếu định nghĩa. Nêu nguồn và mục đích tương thích cũ, tách khỏi phiếu không xác thực đã loại. |
| S1-C9, S2-C1, S2-C2 | Làm rõ | 5.680 là phán quyết trong 391.851 cặp model–câu. 76/18 dùng lựa chọn EvalScope, còn Lighteval cho 75/15. |
| S2-C3 | Giới hạn câu chữ | Trùng byte trong lần audit, không suy ra revision của log công khai. |
| S1-C1, S1-C2, S2-C5, S2-C6, S3-C8 | Làm rõ | 121 bản sao và 12 tệp harness trừ 4 dưới ngưỡng còn 129. Bỏ 4 không áp dụng còn 125, trong đó 120 Other mọi thời điểm. Nhóm sau mốc gồm 52 = 5 Built + 47 Other. Dòng Built thứ sáu dưới ngưỡng. TruthfulQA không thuộc 12 bản có đủ ngày. 127 là số quyết định Included ở bước sàng lọc, cần bảng ánh xạ sang đơn vị kiểm kê. |
| S1-C3, S3-C3 | Làm rõ | 18 họ và 17 họ là hai quy tắc gộp. Cả hai phép tính đều khớp. Nên đặt cạnh nhau. |
| S1-C5, S1-C6 | Làm rõ | Bốn khớp dịch thuộc toàn khung, một thuộc 47 Other. 2.613 cặp trên 30 cạnh có tài liệu và 21.893 cặp câu–cấu hình thuộc hai phép đếm. |
| S1-C7, S2-C7, S3-C1 | Làm rõ | Trong 106 cờ sai khóa, 100 có khóa khác, năm thiếu đề xuất, một trùng khóa gốc. |
| S2-C8 | Sửa cách gọi | Hình 3 dùng “fix kept” cho cả lọc và đổi đáp án. Ghi cụ thể từng thao tác để phù hợp §5.1. |
| S3-C5, S3-C6 | Bổ sung | Dùng bảng 2.611 yêu cầu và phân biệt ngưỡng đánh giá với mặc định. |
| S1-C4, S3-C7 | Bác mâu thuẫn | Hai model hòa thuộc panel 100, không thuộc panel 69. Nhắc lại mẫu để dễ đọc. |
| S2-C4 | Bác mâu thuẫn | 2,13 điểm thuộc phép lọc gốc. 2,14 sau làm tròn thuộc tập đã loại 10 đầu vào khác. |
| S3-C4 | Bác suy luận | Harrier và MEXMA có thể cùng tối ưu ở 0,75 trên hai đường hiệu chỉnh riêng. Trùng ngưỡng chưa chứng minh dùng chung một lần hiệu chỉnh. |

Hai lỗi dàn chữ do người tổng hợp Sonnet phát hiện riêng là khoảng trắng sau 5,700 ở trang 14 và khoảng trắng trong lệnh Python tại trang 32. [Chi tiết, trang và nguồn Sonnet](../mock-review-2026-12-16-sonnet-d9fe2a86/REPORT.md) · [Đối chiếu Sonnet](../mock-review-2026-12-16-sonnet-d9fe2a86/flags.json) · [Chi tiết và nguồn Astra](../mock-review-2026-12-16-astra-d9fe2a86/REPORT.md).

## 5. Thứ tự sửa đề xuất

1. Dùng dữ liệu sẵn có để tách 65/4 khỏi 69/69, nêu phiên bản, trọng số, biên điểm và phạm vi đảo hạng. Sửa các cờ về định nghĩa, mẫu số và tham chiếu.
2. Nếu có nguồn lực mới, ưu tiên tái dựng một đánh giá thực tế đủ câu có đầu ra tự sinh. Giữ đầu ra cố định, ghi lại bước trích đáp án rồi đổi quy tắc cho điểm. Cách này kiểm mức ảnh hưởng ngoài lựa chọn ép A–D. Muốn kiểm tính phổ biến của cơ chế hai trường đáp án thì cần thêm một họ benchmark khác hoặc báo rõ phạm vi tìm kiếm.
3. Đưa bản sao và công cụ về đúng vai trò hỗ trợ. Nếu coi chuyển bản vá đa ngôn ngữ là đóng góp ngang hàng, cần kiểm mù song ngữ, báo sai theo từng loại thao tác và đánh giá đúng chế độ ghi mà người dùng sẽ chạy.

Bản tổng hợp chỉ đánh giá hai bộ review. Chưa chỉnh bản thảo, chạy thêm mô hình hay kiểm độc lập ngữ nghĩa bản dịch.
