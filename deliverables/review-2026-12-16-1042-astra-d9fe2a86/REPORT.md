# Chấm thử ERRATA theo thang mô phỏng ACL 2027 ngày 16/12/2026

**3,00/5 · Weak accept · 0/3 reviewer sẵn sàng bảo vệ bài.** Astra đánh giá cao cách tách ảnh hưởng của đầu vào khỏi cách chấm. R1 và R2 muốn biết kết quả còn đúng đến đâu khi dùng cấu hình đánh giá khác. R3 cần bằng chứng tốt hơn về các bản vá đa ngôn ngữ. P(accept) trung bình 42% là nhận định chủ quan của mô hình.

## 1. Cách chấm

- Bản [PDF nộp](submitted.pdf) tại local main `ce8b47f` trùng SHA-256 D9FE2A86… với bản Sonnet ngày 16/12. Kiểm cả bản trên ổ D và worktree tách rời trên ổ C. Dùng lại [PDF sạch](clean.pdf) của cùng lượt, bỏ số dòng bằng tùy chọn final của ACL. Cả hai có 34 trang. Thảo luận và kết luận ở trang 7–8, Limitations ở trang 9, tài liệu tham khảo từ trang 10.
- Ba phiên riêng GPT-6.3 Astra, xhigh, dùng cùng bộ [hướng dẫn](review-guidelines.md). Mỗi phiên chỉ được đọc [chữ trích từng trang bằng pdftotext](paper.txt) và brief. Không dùng MarkItDown. Hình chỉ có chú thích và phần chữ trích được. Không cấp mã nguồn hay ZIP cho reviewer. Giữ nguyên hồ sơ, thang điểm, mức giả định nhận bài 20% và phần hiệu chỉnh của vòng trước. Đây là mô phỏng cho tác giả. Không cộng điểm điều phối viên.
- Điều chỉnh theo yêu cầu tác giả từ Sonnet sang Astra. Khởi tạo ban đầu gặp lỗi 33 trên Windows và timeout. Khi tệp khóa đọc được trở lại, ba phiên tách riêng chạy đồng thời. Những lần khởi tạo hỏng chưa có điểm. [Kiểm tra đầu vào](read-coverage.json) tìm thấy toàn bộ 20.154 đơn vị cách nhau bởi khoảng trắng của 4.502 dòng trong các đoạn trả về cho từng phiên. Việc đối chiếu dùng các chuỗi bảy đơn vị liên tiếp. Các phiên có thể gộp nhiều khối 200 dòng mỗi lần đọc. Không có thông tin chi phí hoặc nhiệt độ. Ba lượt cùng mô hình có thể có thiên lệch chung.
- Người tổng hợp đọc cả bài, chạy lại [kiểm tra ngoại tuyến](verify-study.json) và tính riêng từ các bảng trong commit. Không huấn luyện hoặc sinh dự đoán mới. [Điều kiện chạy](manifest.json) và [điểm có thể tính lại](results.json).

## 2. Điểm từng giám khảo

| Thang | [R1 · Đánh giá NLP](review-r1.md) | [R2 · Phương pháp](review-r2.md) | [R3 · Hạ tầng đa ngôn ngữ](review-r3.md) |
|---|---:|---:|---:|
| Overall merit | 3 | 3 | 3 |
| Expertise /4 | 4 | 4 | 4 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 4 | 4 | 4 |
| Evaluation | 4 | 4 | 4 |
| Presentation | 4 | 4 | 4 |
| Relevance to ACL | 5 | 5 | 5 |
| P(accept) | 45% | 43% | 38% |
| Major / minor | 2 / 4 | 1 / 5 | 2 / 4 |

## 3. Điểm tổng hợp

| Thang | Astra 16/12 | Astra 15/12 | Δ Astra | Sonnet 16/12 cùng PDF |
|---|---:|---:|---:|---:|
| Overall | 3 | 3 | 0 | 3 |
| Overall theo expertise | 3 | 3 | 0 | 3 |
| Expertise | 4 | 4 | 0 | 3,67 |
| Novelty | 3 | 3 | 0 | 3 |
| Technical soundness | 4 | 4 | 0 | 3,33 |
| Evaluation | 4 | 4 | 0 | 3 |
| Presentation | 4 | 4 | 0 | 3 |
| Relevance | 5 | 5 | 0 | 4 |
| P(accept) | 42% | 40,67% | +1,33 điểm % | 30% |
| Độ lệch Overall | 0 | 0 | 0 | 0 |
| Bảo vệ bài (≥4) | 0 | 0 | 0 | 0 |
| Phản đối mạnh (=1) | 0 | 0 | 0 | 0 |

Theo mục 9.3 của hướng dẫn, 3,0 nằm trong vùng ranh giới. Thiếu người bảo vệ nên mức đánh giá chung hạ một bậc, nghiêng về loại. Nhãn từng reviewer vẫn là Weak accept. Quy tắc này chỉ dùng trong mô phỏng.

## 4. Điểm mạnh chung

| Kết quả thuyết phục | Ai nêu |
|---|---|
| Hai task nạp cùng file nhưng chấm khác toàn bộ 100 đề xuất. Kiểm qua loader phát hiện khác biệt giữa số 0 và chuỗi “0”. | R1, R2, R3 |
| Tách lọc câu, đổi đáp án và viết lại lựa chọn. Giải thích 5.680 lần đổi phán quyết dù mức tăng ròng chỉ là 3.004. | R1, R2, R3 |
| Kiểm tra độ nhạy và tái dựng các điểm công khai theo từng câu. | R1, R2, R3 |
| Qwen cho thấy thay đầu vào làm giảm số câu được điểm, trong khi đổi quy tắc chấm lại tăng số câu được điểm. | R1 đặc biệt nhấn mạnh |
| Quy trình kiểm tra và các mức tái lập giúp người dùng hiểu cần lưu gì khi công bố điểm. | R1, R2, R3 |

## 5. Điểm yếu chung

| Vấn đề | Mức và người nêu | Đối chiếu |
|---|---|---|
| Bằng chứng thực tế còn hẹp | Major R1-W1, R2-W1, minor R3-W5 | §5.4–5.5, B.1–3. Hai lượt công khai cùng 342 câu và 5 khóa. Qwen chọn A–D. GSM8K chấm lại và MMLU-Pro đổi phiên bản kiểm tra cơ chế khác. |
| Mẫu bản sao có cơ hội áp dụng sửa lỗi | Major R1-W2, minor R2-W4 | §6.1. Trong 47 mục Other, 12 có bản cập nhật tải được và tệp đủ muộn. Chỉ 5 là sửa lỗi, đều GSM8K. |
| Độ tin cậy và phạm vi của bản vá dịch | Major R3-W1, minor R1-W5, R2-W5 | B.6. Tham chiếu dùng chung ID hoặc vị trí. Khớp hàng chưa chứng minh nghĩa còn nguyên. |
| Ngưỡng và thao tác ghi | Major R3-W2, minor R3-W3 và R2-W5 | B.6, C. Mặc định 0,62 từng xóa nhầm hàng Hindi, thí nghiệm 0,65 tránh ca đó. Tệp ứng viên có thể chứa REVIEW. Tỷ lệ nối sai khi bản đối ứng bị xóa là 7,1% ở bảng 17, vượt mục tiêu 5%. |
| Tái dựng liên kết riêng và trọng tâm | Minor R1-W6, R2-W6, R3-W4/W6 | Phụ lục D. Có thể cộng lại trạng thái từ bảng. Một số liên kết và bản sao gốc vẫn riêng tư. |
| Giá trị tăng thêm và chi phí của kiểm thử A–D | Minor R1-W3 | §3 và A. Các mask khớp target trong trace. Cần tách phần loader đã phát hiện khỏi phần phải chạy scorer mới kiểm được. |
| Độ nhạy với phiên bản, nhóm đáp án và đảo hạng | Minor R1-W4, R2-W2/W3 | B.1 và B.5. EvalScope 1.9.0 khác bản audit ở 3/22.800 verdict. Các nhóm đáp án có tác động khác nhau. Xem mục 10. |

## 6. Câu hỏi gộp cho tác giả

1. Có thể tái dựng trọn bộ câu trả lời tự sinh, cách trích đáp án và điểm công khai của một lượt Redux khác không? Có ví dụ hai grader đọc cùng dữ liệu sửa lỗi và chấm khác ngoài họ MMLU không?
2. Trong 45 cấu hình đã xem, cấu hình nào đủ điều kiện đối chiếu? Những bản sao nào vừa có phụ thuộc đánh giá đã xác nhận, vừa có tệp sau mốc sửa? Kết quả còn gì khi bỏ liên kết dịch thiếu ID và chỉ giữ phần tái dựng công khai?
3. Lỗi nào chỉ chạy scorer mới thấy sau khi kiểm tập ID, lựa chọn và target từ loader? Chi phí tăng thêm bao nhiêu?
4. Nếu chỉ thay 100 khóa, bao nhiêu model tăng, hòa hoặc giảm ở từng panel, kể cả khi bỏ virology? Cặp model nào đảo hạng ổn định qua các quy tắc xử lý hòa và fallback?
5. Với 2.611 yêu cầu dịch, mỗi phương pháp nhầm hàng, nhầm lựa chọn, bỏ qua hay chưa đủ chứng cứ bao nhiêu lần? Tách được theo hành động, AUTO/REVIEW, ngôn ngữ và ngưỡng chưa? Có chế độ chỉ ghi AUTO và kiểm mù song ngữ không?
6. Ở cùng trần 5% nối sai, recall từng ngôn ngữ ra sao? Vì sao mặc định 0,62 và có bao nhiêu thay đổi khi sang 0,65?

## 7. Việc có thể giúp tăng điểm

1. Ưu tiên một lượt đánh giá độc lập đầy đủ có đầu ra tự sinh và cách trích đáp án truy được. Nếu chưa có, báo rõ tiêu chí tìm, danh sách đủ điều kiện và các trường hợp có hoặc không có bất đồng. Tách bằng chứng ngoài MMLU theo cơ chế.
2. Đưa phân rã theo model sát Bảng 4, nêu rõ các cặp đảo hạng còn giữ qua từng kiểm tra. Dùng ví dụ Qwen để chỉ ra phần chênh do đổi đầu vào và phần do đổi cách cho điểm.
3. Giữ phần công cụ ở vai trò hỗ trợ. Đưa số đếm theo hành động vào phụ lục. Nếu muốn khẳng định an toàn triển khai, cần kiểm độc lập ngữ nghĩa, chi phí, ngưỡng và trường hợp phải hoãn.

## 8. Kiểm từng cờ

### 8.1 Xác nhận

| Cờ | Trang | Kết quả |
|---|---|---|
| R1-C1 | 24, 26 | Phụ lục C nói Bảng 13 xác định năm bản phụ thuộc embedding. Có chín dòng dịch ghi cùng nhãn cascade. Không có ký hiệu để phân biệt năm dòng dùng embedding. Hình 4 tách nhóm này. Có thể trỏ thẳng tới Hình 4 hoặc đánh dấu năm dòng 43–45, 47–48 trong nguồn bảng. <file path="manuscript/sections/appendix_c_lineage.tex" lines="16-16" /> <file path="manuscript/sections/tab_allcopies.tex" lines="39-57" /> |

### 8.2 Hợp lý

| Cờ | Trang | Kết quả |
|---|---|---|
| R2-C1 | 12–13, 33 | Bảy nhóm cộng thành 9.614 bản ghi hiện hành. Bảng 18 dùng macro RecN cho toàn bộ 9.618 bản ghi tái dựng. Mã dựng bổ sung bốn yêu cầu bỏ câu MMLU từng bị gắn cờ ở Redux 1.0 rồi được ghi ok ở 2.0. Nên ghi “9,614 current records and four withdrawn MMLU records”. <file path="manuscript/sections/appendix_e_terms.tex" lines="32-32" /> <file path="manuscript/sections/numbers.tex" lines="757-757" /> <file path="release/reproduce/hydrate_records.py" lines="392-425" /> <file path="analyses/action-postconditions/README.md" lines="3-3" /> |

### 8.3 Loại

Không loại toàn bộ cờ nào. Số 9.618 đúng cho dữ liệu tái dựng. R3 không nêu lỗi kiểm được. Không có cờ nào làm thay đổi kết quả chấm Redux.

## 9. So với lượt trước

- Astra 15/12 dùng bản BC09560D, 46 trang. Cùng model, mức suy luận, hồ sơ và thang điểm. Bản 34 trang đã bỏ kết quả theo quy tắc subset-aware từng thiếu định nghĩa. Các đoạn về formula-positive, placebo CLEAN và cách liệt kê bảy số đọc lại cũng không còn dưới dạng cũ. Đây là thay đổi phạm vi bài. Không suy ra các phân tích cũ đã được kiểm lại.
- Qwen cho thêm chứng cứ thực nghiệm. R1 gọi đây là phần thực tế thuyết phục nhất. Cả ba vẫn nêu giới hạn do chỉ chọn chữ cái. Chênh 1,33 điểm phần trăm của P(accept) không đủ để quy cho chỉnh sửa cụ thể.
- [Sonnet 16/12](../mock-review-2026-12-16-sonnet-d9fe2a86/REPORT.md) đọc đúng PDF này. Hai model đều cho 3/3/3. Sonnet chấm phụ thấp hơn. Các lỗi Sonnet đã xác nhận vẫn còn trên cùng bản, gồm thuật ngữ historical vote IDs, khoảng trắng mất trong lệnh GSM8K và sau 5,700 ở trang 14. Không cộng cờ hoặc điểm hai model với nhau.

## 10. Bằng chứng có thể dùng cho rebuttal hoặc bản sửa

Các tính toán dưới đây do người tổng hợp thực hiện sau khi chốt đầu vào chấm. Chúng không được gửi tới reviewer. Xem [phép tính từ bảng gốc](coordinator-checks.json) và [kiểm tra bổ sung](cross-checks.json).

| Phê bình | Có thể trả lời ngay | Giới hạn |
|---|---|---|
| R2 về 69 model | Chỉ thay khóa có 65 tăng, 0 hòa, 4 giảm. Chỉ mở rộng đáp án có 69 tăng. Kết hợp có 69 tăng. Mức trung bình tương ứng +0,6081 và +0,1585 điểm phần trăm cho từng thành phần. | Chưa tính riêng 100 model hoặc bỏ virology cho câu hỏi này. <file path="release/study/grading_changes.csv" /> |
| R2 về đảo hạng | 8 cặp trên 5.679 câu, 5 cặp sau loại lệch đầu vào, 6 cặp khi tắt fallback văn xuôi. Có 4 cặp cùng đảo ở cả ba phép so riêng. Tên cặp trong JSON. | Cả ba đều lấy cực đại đầu tiên. Chưa kiểm giao với quy tắc chọn cực đại cuối hay chia đều. <file path="release/study/native_model_counts.csv" /> |
| R3 về 2.611 yêu cầu mỗi phương pháp | Theo tham chiếu tự động, ghép ID/vị trí có 2.596 khớp, 3 sai hàng, 0 sai lựa chọn, 11 chưa rõ, 1 bỏ qua. Linter 0,65 có 2.335 khớp, 3 sai hàng, 1 sai lựa chọn, 10 chưa rõ, 262 bỏ qua. | Sai theo tham chiếu có thể do tham chiếu sai. Không coi đây là độ chính xác ngữ nghĩa. <file path="release/study/triage_summary.csv" /> |
| R1 về kiểm grader và phiên bản | 66.920 lựa chọn khớp mask tái dựng. Hai phiên bản EvalScope khác ở 3/22.800 lượt thử, làm tăng ròng 3.033 so với 3.004 trên panel 69. | Năm khóa A bị bỏ sót khi dùng sai kiểu dữ liệu chứng minh vai trò của loader. Chưa đo lợi ích tăng thêm của scorer so với chỉ kiểm target sau loader. <file path="manuscript/sections/appendix_b_details.tex" /> |

## Phụ lục tệp gốc

[Brief R1](brief-r1.txt) · [Brief R2](brief-r2.txt) · [Brief R3](brief-r3.txt) · [R1](review-r1.md) · [R2](review-r2.md) · [R3](review-r3.md) · [Văn bản](paper.txt) · [Tính điểm](score.py) · [Kết quả](results.json) · [Kiểm toán](coordinator.py) · [Tính phần giao và số đếm](cross-checks.py).

Chạy hai script kiểm toán từ gốc checkout ce8b47f. Bản lưu tính lại điểm Astra ngày 16/12 và đọc điểm Sonnet từ thư mục bên cạnh. Điểm đối chiếu Astra ngày 15/12 lấy từ previous_astra trong results.json.
