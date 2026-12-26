# Chấm mù ACL 2027 · Do Benchmark Corrections Propagate?

**89D766FF · 3/3/3 Weak Accept.** Novelty tăng một phiếu. Evaluation giảm hai phiếu. Chưa có người chấm Overall 4. P trung bình 41% là cảm nhận chủ quan trong mô phỏng.

## 1. Cách chấm
Ngày 21/12/2026, paper/p02-cross-benchmark @ a8995f1 với 68 đường dẫn chưa commit. Ba lượt độc lập GPT-6.3 Astra xhigh qua codex-d5511f3b48, thang nội bộ như 970BD733, giả định hiệu chỉnh 20%, không dùng thang ARR. Chỉ đổi tên và số dòng trong brief. Bản review và bản sạch chỉ đổi tùy chọn ACL, cùng 41 trang, thân bài 1–8, Limitations 9, References 10, Appendix A 13. pdftotext ghép theo trang, 5.478 dòng. Reviewer đọc chữ và chú thích, không thấy ảnh. Đã yêu cầu đọc lại từng đoạn tối đa 200 dòng khi đầu ra gộp bị cắt. Đối chiếu các dòng có chữ với đầu ra từng lượt không thấy thiếu. Không có chi phí hay nhiệt độ chi tiết. Cùng model có thể gây tương quan giữa các phiếu.

## 2. Điểm từng reviewer
|Tiêu chí|A · Benchmark|B · Phương pháp|C · Hạ tầng|
|---|---:|---:|---:|
|Overall|3|3|3|
|Expertise|4|4|4|
|Novelty|4|3|3|
|Technical soundness|4|4|4|
|Evaluation|4|3|3|
|Presentation|4|4|4|
|Relevance|5|5|5|
|P chủ quan|43%|37%|43%|

## 3. Tổng hợp
|Thang|89D766FF|970BD733|Chênh|
|---|---:|---:|---:|
|Overall và theo expertise|3|3|0|
|Expertise|4|4|0|
|Novelty|3,33|3|+0,33|
|Technical|4|4|0|
|Evaluation|3,33|4|−0,67|
|Presentation|4|4|0|
|Relevance|5|5|0|
|P|41%|42%|−1 đpt|
|Biên độ Overall|0|0|0|
|Overall ≥4 hoặc bằng 1|0|0|0|

Theo quy ước nội bộ, trung bình thuộc vùng ranh giới và bị hạ một bậc vì không có người sẵn sàng bảo vệ. Đây là mô phỏng. Không lấy điểm người tổng hợp vào trung bình.

## 4. Điểm mạnh
A, B, C đều nhận ra câu hỏi về đường đi của bản sửa ngay câu mở đầu và chọn Redux làm bằng chứng chính. A S1 khen rõ ranh giới với nghiên cứu truy vết câu lỗi sang bản sao. Kiểm grader gốc, thay từng trường và tách tác động lọc với thay đáp án là phần thuyết phục nhất.

## 5. Điểm yếu
- A/B/C W1 Major. Chưa biết có bao nhiêu cặp cùng bản dữ liệu và cùng câu thực sự có thể chọn giữa hai khóa. Chín cặp truy lại, bốn cặp cùng dữ liệu, hai cặp thử chấm chưa trả lời được. Chỉ Redux dương tính.
- B W2 Major, A W3 và C W5 Minor. Hai panel dùng chung câu. Hai log Lighteval đủ bộ cùng tác giả. EvalScope công khai chỉ có năm khóa thay trong 342 câu.
- C W2–3 Major, A W4 và B W6 Minor. Thiếu đối chứng song ngữ độc lập và rủi ro ghi cả ứng viên REVIEW. B W5, C W4 muốn kiểm khi mất đối ứng và so ở cùng mức an toàn.
- A W2, W5 và C W6 Minor. Phạm vi census, chi phí dùng manifest và phần dữ liệu riêng. B W3–4 Minor. Hoán vị theo môn và cách trích đáp án HLE.

## 6. Câu hỏi chung
Có bao nhiêu cặp thật sự đủ điều kiện? Độ lớn còn giữ trong log đầy đủ dùng khóa sửa và khi kiểm soát môn? Người đọc có thể dựng lại ghép bản dịch, phân biệt lệnh xóa với thiếu khóa, kiểm từng nhóm sửa và đo chi phí rà tay đến đâu?

## 7. Việc có thể tăng điểm
Ưu tiên định nghĩa tập cặp có hai khóa rồi chạy thử kể cả khi mọi cặp đồng ý. Tiếp theo là replay công khai đủ bộ và kiểm độc lập các bản dịch. Chỉ tăng số lượng bản sao sẽ không giải quyết W1.

## 8. Kiểm các cờ
- A C1 và C C3, trang 38–39, xác nhận. appendix_e_terms.tex dòng 36, 70–74 gọi “three checks” nhưng Bảng 28 liệt kê ba mức tái lập, mức cuối là dữ liệu giữ riêng. Đổi thành “three reproducibility tiers”. 
- C C1, trang 1 và 13, xác nhận thiếu điều kiện. Bảng 8 có 133 dòng, trừ 4 dưới ngưỡng còn 129 đủ điều kiện. Thêm “eligible” ở abstract. Con số 129 đúng.
- C C2, trang 14, xác nhận đơn vị không nhất quán ở appendix_a_copies.tex dòng 54. post_outcomes.csv dòng 14 cho 87 cặp câu–cấu hình khớp trên 29 cấu hình và ba ID, cả ba đã khớp ở cha. Nên định nghĩa riêng cả hai. Trang 8 đã nêu rõ.
- B không nêu lỗi kiểm được. Không có cờ phải loại. Các ý về khái quát, tính độc lập và độ tin cậy là mối lo hợp lý, không chứng minh phép tính sai.

## 9. So với trước
Bản 700FC26B từng được Novelty 4/4/4. So với 970BD733, chỉ A tăng Novelty. Cả ba vẫn coi 100 câu là một ca. Nội dung chữ trang 9–41 khớp vòng trước sau chuẩn hóa khoảng trắng. §7 đã giới hạn câu dẫn Bảng 27 vào các phép so chính, bảng chưa có dòng riêng cho HELM đủ bộ. Giới hạn về mẫu số và linter còn nguyên. Không thể kết luận nguyên nhân thay đổi điểm từ hai nhóm mô phỏng.

## 10. Nhận định riêng
Giữ cách mở bài này. Trả lời W1 bằng điều kiện ghép và bằng chứng quan sát thực thi trong B.4. Tách câu hỏi về tần suất khỏi bằng chứng tồn tại. Chưa có căn cứ nói cách viết mới làm chất lượng đánh giá thực nghiệm giảm.

## Tài liệu
[a1](a1.md) · [a2](a2.md) · [a3](a3.md) · [điểm](scores.json) · [cấu hình](manifest.json) · [bài](submitted.pdf) · [bản trích](paper.txt). Cùng thư mục có brief-r1 đến r3, coverage-a1 đến a3, pages.json và map.json.
