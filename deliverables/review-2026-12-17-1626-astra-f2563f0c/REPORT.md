# Chấm lại P05-ERRATA · 17/12/2026

**3/5 (Weak accept) ở cả ba phiếu GPT-6.3 Astra xhigh.** So với vòng Astra trên bản C7B83B29, điểm Evaluation tăng từ 3,67 lên 4,00 và Overall giữ nguyên. LoCoMo mở rộng bằng chứng về tác động của việc loại câu sang đánh giá câu trả lời mở. Hai reviewer vẫn xếp giới hạn về bằng chứng từ các lượt đánh giá công khai vào nhóm major. Reviewer hạ tầng nêu hai điểm major về bản vá đa ngôn ngữ. [Phiếu R1](a1.md) · [Phiếu R2](a2.md) · [Phiếu R3](a3.md)

## 1. Bản chấm và cách chạy

- Bản Redux, MMLU-Pro và LoCoMo trên nhánh paper/p02-cross-benchmark tại 680769f, có thay đổi chưa commit. PDF F2563F0C dựng lại khớp từng byte. Bản nộp và bản bỏ số dòng đều dài 36 trang, với thân bài tám trang và Limitations bắt đầu ở trang chín. [Bản nộp](submitted.pdf) · [Bản sạch](clean.pdf) · [Mã băm](manifest.json)
- Ba phiên Astra độc lập nhận cùng bản chữ trích từng trang bằng pdftotext UTF-8 và một brief riêng. So với 17/12 trước đó, chỉ thay số trang và số dòng. Reviewer đọc văn bản và chú thích hình. Nhật ký lưu có ngắt bớt đầu ra của một số lệnh, vì vậy độ phủ đọc từng dòng của từng reviewer chưa được xác minh độc lập. Các phiếu đều có đủ phần và trang dẫn chiếu. Người tổng hợp đọc bản trích và đối chiếu ba cờ vào nguồn. [Bản trích](paper.txt) · [Brief R1](brief-r1.txt) · [Brief R2](brief-r2.txt) · [Brief R3](brief-r3.txt)
- Ba phiên Claude được khởi chạy trước khi tác giả thu hẹp phạm vi. Cả ba đã dừng và bảng điểm chỉ dùng Astra. Chi phí và nhiệt độ thực tế chưa được ghi nhận. Đây là thang mô phỏng do tác giả dùng, với mức 4 dành cho người sẵn sàng bảo vệ bài.
- Bộ kiểm ngoại tuyến từ các bảng đã lưu chạy thành công. Các phép tính LoCoMo và Redux sampled được kiểm từ bảng tổng hợp trong repo. [JSON đối chiếu](verify-study.json)

## 2. Điểm từng reviewer

| Thang | R1 · Đánh giá NLP | R2 · Phương pháp | R3 · Hạ tầng đa ngôn ngữ |
|---|---:|---:|---:|
| Overall | 3 | 3 | 3 |
| Expertise /4 | 4 | 4 | 4 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 4 | 4 | 4 |
| Evaluation | 4 | 4 | 4 |
| Presentation | 4 | 4 | 4 |
| Relevance | 5 | 5 | 5 |
| P(accept) | 48% | 43% | 42% |
| Major / minor | 1 / 4 | 1 / 5 | 2 / 4 |

## 3. Điểm tổng hợp

| Thang | Astra bản F2563F0C | Astra bản C7B83B29 | Chênh lệch |
|---|---:|---:|---:|
| Overall | 3,00 | 3,00 | 0 |
| Overall theo expertise | 3,00 | 3,00 | 0 |
| Expertise | 4,00 | 4,00 | 0 |
| Novelty | 3,00 | 3,00 | 0 |
| Technical soundness | 4,00 | 4,00 | 0 |
| Evaluation | 4,00 | 3,67 | +0,33 |
| Presentation | 4,00 | 4,00 | 0 |
| Relevance | 5,00 | 5,00 | 0 |
| P(accept) mô phỏng | 44,33% | 43,00% | +1,33 điểm % |
| Độ lệch Overall | 0 | 0 | 0 |
| Phiếu đạt 4 hoặc 5 | 0 | 0 | 0 |
| Phiếu điểm 1 | 0 | 0 | 0 |

Vòng Astra ngày 16/12 cũng cho 3/3/3, Evaluation trung bình 4,00. Vì vậy, mức tăng Evaluation khôi phục điểm phụ của vòng 16/12. Theo hướng dẫn mô phỏng, 3/5 ở vùng ranh giới và không có phiếu bảo vệ bài. P(accept) là đánh giá chủ quan của ba lượt mô phỏng. [Điểm mới](scores.json) · [Điểm mốc 17/12](previous.json)

## 4. Điểm mạnh chung

| Điểm mạnh | Phiếu |
|---|---|
| Hai task đọc cùng file và chấm khác toàn bộ 100 đề xuất thay đáp án. Can thiệp riêng từng trường giải thích nguồn khác biệt. | R1, R2, R3 |
| Giữ nguyên dự đoán, tách loại câu và đổi đáp án, đếm cả số lượt thêm và mất điểm. | R1, R2, R3 |
| Kiểm độ nhạy theo môn, các quy tắc xử lý hòa và từng nhóm thay đổi đáp án. | R1, R2, R3 |
| LoCoMo bổ sung câu trả lời mở. Tác động do lọc xác định được khi giữ điểm từng câu cố định. | R1, R2 |
| MMLU-Pro nối khóa của từng revision với hai điểm leaderboard. Cách báo dữ liệu và quy tắc chấm đủ cụ thể để áp dụng. | R1, R2, R3 |

## 5. Điểm yếu chung

| Vấn đề | Phiếu | Đối chiếu |
|---|---|---|
| Mức ảnh hưởng trong các lượt công khai | R1-W1, R2-W1 major, R3-W5 minor | Hai lượt EvalScope đến từ cùng báo cáo, mỗi lượt 342 câu và chỉ gặp năm khóa đơn thay đổi. HELM và bảy checkpoint cung cấp phép chấm lại có kiểm soát. LoCoMo cho thấy tác động lọc trên các phản hồi đã lưu. |
| Linter trên bản dịch | R3-W1/W2 major, R1-W4 và R2-W5 minor | Tham chiếu tự động dùng chung một phần tín hiệu với phương pháp được đánh giá. Mặc định 0,62 từng cho một ca xóa nhầm và chế độ ghi có thể đưa REVIEW vào bản ứng viên. |
| Phạm vi census | R1-W2, R2-W4, R3-W3 minor | Nhóm 47 Other gồm các kiểu cập nhật khác nhau. Chỉ năm bản có bản sửa lỗi tải được và file đủ muộn, đều thuộc GSM8K. |
| Đổi điểm và đảo hạng | R1-W3, R2-W2/W3 minor | Trên panel 69, thay khóa đơn tăng 0,608 điểm phần trăm, còn 0,291 khi bỏ virology. Các cặp đảo hạng nhạy với quy tắc xử lý hòa. |
| Chi phí áp dụng và khả năng tái lập | R1-W5, R2-W6, R3-W4/W6 minor | Còn thiếu chi phí làm một audit mới, thời gian kiểm tay và dữ liệu để dựng lại một số liên kết riêng. |

## 6. Câu hỏi có thể ảnh hưởng điểm

1. Có lượt Redux công khai độc lập, đủ 5.700 câu và đủ phản hồi gốc để tái lập cách trích và tổng điểm đã công bố không?
2. Trong 47 bản Other, bản nào có bằng chứng đã nạp một file đủ muộn để tiếp nhận bản sửa tương ứng?
3. Có thể bóc kết quả linter theo relabel, deletion và AUTO/REVIEW để xác định khối lượng kiểm tay không?
4. Nếu một nhóm mới muốn áp dụng quy trình audit, mỗi bước cần bao nhiêu công, thời gian và dung lượng?

## 7. Việc reviewer cho là có thể tăng điểm

1. Tái dựng thêm một lượt đánh giá công khai có đủ phản hồi, cách trích đáp án và điểm từng câu. Nếu tìm có giới hạn mà vẫn thiếu, báo rõ điều kiện tìm và mắt xích còn khuyết.
2. Ưu tiên một phép kiểm nhỏ về chi phí áp dụng quy trình và cho thấy thông tin nào chỉ xuất hiện sau khi chạy grader.
3. Giới thiệu linter như công cụ phát hiện ứng viên cần rà. Nếu giữ tuyên bố về chất lượng vá tự động, cần kiểm chứng độc lập theo loại thao tác và điều kiện ghi thực tế.

## 8. Đối chiếu ba cờ

| Cờ | Kết luận | Căn cứ |
|---|---|---|
| R1-C1, trang 2 và 5 | **Hợp lý.** Câu nêu phương pháp cần giới hạn vào phép so chính trên cùng lựa chọn. | Bảng 3 có phép ước tính toàn bộ 5.700 câu, tái dùng chữ cái trên 21 câu có lựa chọn bị viết lại, kèm cận khi coi điểm của chúng là chưa biết. Phép so chính bỏ 21 câu. <file path="manuscript/sections/04_method.tex" lines="13-17" /> <file path="manuscript/sections/06_results.tex" lines="84-87" /> |
| R1-C2, trang 6 và 28, 31 | **Hợp lý.** Chú thích Bảng 7 thiếu mẫu số MMLU. | Bảng 7 chỉ xét 100 đề xuất thay khóa. Bảng 13 xét 370 cờ Redux và ghi 101 cờ có mặt ở bản Generative. Hai số theo hai tập khác nhau. <file path="manuscript/sections/tab_outcomes.tex" lines="16-16" /> <file path="manuscript/sections/appendix_a_copies.tex" lines="47-52" /> <file path="manuscript/sections/tab_allcopies.tex" lines="59-61" /> |
| R3-C1, trang 16 và 29 | **Xác nhận nhãn nhóm thiếu chính xác.** | Bảng 14 có 0 ở dòng Translations và 4 ở Undoc.†. Trong văn bản nên gọi là nhóm bản dịch không có liên kết nguồn được ghi nhận. Tổng 4 giữ nguyên. <file path="manuscript/sections/appendix_a_copies.tex" lines="117-117" /> <file path="manuscript/sections/tab_families.tex" lines="17-18" /> |

R2 không nêu cờ. Cả ba cờ liên quan phạm vi hoặc nhãn trình bày.

## 9. So với vòng trước

- Phép so sánh LoCoMo xác nhận hai bộ công cụ dùng cùng danh sách 99 câu bị tranh luận với hai cách xử lý. Hồi cứu trên mười cấu hình công khai với phán quyết cố định cho +2,83 điểm phần trăm khi loại các câu đó. Chênh lệch do thay tham chiếu vẫn lẫn biến thiên giữa các lần gọi judge. <file path="manuscript/sections/07_census.tex" lines="66-80" /> <file path="manuscript/sections/appendix_b_details.tex" lines="45-58" />
- Bảy checkpoint bổ sung cho +0,89 điểm phần trăm khi đổi tập đáp án được chấp nhận. Chỉ dùng lượt sinh đầu, kể cả đầu ra lỗi định dạng, cho +0,84. Đây là bằng chứng về tác động trên tập câu trả lời được lưu. Kết quả của các lượt harness công khai có cách sinh và trích đáp án khác vẫn cần bằng chứng riêng. <file path="manuscript/sections/06_results.tex" lines="96-98" /> <file path="manuscript/sections/appendix_b_details.tex" lines="269-281" />
- Cờ cũ về quy trình cộng mẫu và nhãn đã nhẹ đi. Bảng 10 đã nối các mẫu số census và bản hiện tại giải thích hai số ròng 3.004 và 3.033 theo phiên bản EvalScope. Hai phiếu vẫn yêu cầu thông tin cơ hội tiếp nhận ngay trong thân bài. <file path="manuscript/sections/appendix_a_copies.tex" /> <file path="manuscript/sections/06_results.tex" lines="60-64" />

## 10. Hướng trả lời phản biện

| Phê bình | Bằng chứng và giới hạn |
|---|---|
| Khác biệt chỉ có ở MMLU? | Redux cho cơ chế đọc hai trường đáp án trong cùng dữ liệu. MMLU-Pro kiểm khóa thay theo revision. LoCoMo mở rộng cơ chế chọn câu sang đánh giá mở. <file path="manuscript/sections/07_census.tex" /> |
| Điểm tăng do đâu? | Trên LoCoMo, giữ nguyên phán quyết cho từng câu. Trong mười cấu hình, câu bị loại được điểm 32,93% và câu giữ lại được điểm 76,93%. Bảng 8 đo hệ quả của mẫu số và nhóm câu được giữ. [Đối chiếu](verify-study.json) |
| Kết quả trên bản dịch dùng được đến đâu? | Table 18 đo mức khớp với tham chiếu tự động. Công cụ có thể đề xuất để rà thủ công, và các ca lệch nghĩa hoặc sai dòng cần kiểm riêng. <file path="manuscript/sections/appendix_b_details.tex" /> |

Tệp gốc gồm ba phiếu, ba brief, PDF nộp, PDF sạch, bản trích và [script tính điểm](score.py).
