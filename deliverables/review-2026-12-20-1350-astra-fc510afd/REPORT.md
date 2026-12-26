# Chấm thử ACL 2027 · From Published Corrections to Grading Decisions in NLP Benchmarks
20/12/2026 · FC510AFD · 38 trang · 3 phiếu GPT-6.3 Astra xhigh

**3/5 ở cả ba phiếu (Weak accept).** Chưa có ai sẵn sàng bảo vệ bài ở mức 4. Cả ba đánh giá cao phép kiểm Redux và đều hỏi về độ ổn định của 44 cặp đảo hạng HLE. [R1](a1.md) · [R2](a2.md) · [R3](a3.md)

## 1. Cách chấm

- Chốt [PDF](submitted.pdf) ở worktree 648f1a03, nhánh paper/p02-cross-benchmark, HEAD c2f9f4f với 42 đường dẫn chưa commit. Dựng lại bằng latexmk từ bản sao nguồn, trùng SHA-256. Chỉ đổi tuỳ chọn ACL review sang final để bỏ số dòng ở [bản sạch](clean.pdf). Cả hai bản có 38 trang. Kết luận ở trang 8, Limitations trang 9 và References trang 10.
- Ba phiên độc lập dùng lại brief ngày 17/12, chỉ cập nhật số trang và số dòng. Trích UTF-8 bằng pdftotext với mốc từng trang để đọc bài hai cột. Mỗi phiên chỉ được đọc brief riêng và [văn bản](paper.txt). Cả ba xác nhận đọc đủ 5.290 dòng sau khi lấy lại phần bị ngắt. [Xác nhận của từng phiên](coverage.json) là tự báo cáo vì nhật ký công cụ lưu lại có thể bị cắt. Reviewer không đánh giá chất lượng hình. Không ghi nhận được nhiệt độ hay chi phí.
- Đây là ba góc nhìn của cùng một model, dùng thang mô phỏng của tác giả. Mốc hiệu chỉnh 20% do brief đặt. P(accept) chỉ là nhận định chủ quan về ACL main. Không gộp điểm nội bộ hay Sonnet. Người tổng hợp đọc đủ 38 trang, kiểm lại nguồn và tính điểm sau khi chốt phiếu. Các kiểm tra bổ sung bên dưới không sửa điểm.
- [Kiểm ngoại tuyến](verify-study.json) từ các bảng phát hành chạy thành công. [Kiểm nguồn Bảng 17](check-public.txt) khớp cả hai lượt khi dùng 114 tệp log-likelihood và một model card đã đối chiếu SHA-256. Các kiểm tra trong báo cáo có phạm vi giới hạn. Chưa chạy toàn bộ test của repo.

## 2. Điểm từng reviewer

| Thang | R1 · Benchmark NLP | R2 · Phương pháp | R3 · Hạ tầng đa ngôn ngữ |
|---|---:|---:|---:|
| Overall | 3 | 3 | 3 |
| Expertise /4 | 4 | 4 | 4 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 4 | 4 | 4 |
| Evaluation | 4 | 3 | 3 |
| Presentation | 4 | 4 | 4 |
| Relevance | 5 | 5 | 5 |
| P(accept) | 47% | 39% | 46% |
| Major / minor | 2 / 3 | 1 / 4 | 1 / 4 |

## 3. Điểm tổng hợp

| Thang | 20/12 · FC510AFD | 17/12 · F2563F0C | Thay đổi |
|---|---:|---:|---:|
| Overall | 3,00 | 3,00 | 0 |
| Overall theo expertise | 3,00 | 3,00 | 0 |
| Expertise | 4,00 | 4,00 | 0 |
| Novelty | 3,00 | 3,00 | 0 |
| Technical soundness | 4,00 | 4,00 | 0 |
| Evaluation | 3,33 | 4,00 | −0,67 |
| Presentation | 4,00 | 4,00 | 0 |
| Relevance | 5,00 | 5,00 | 0 |
| P(accept) | 44,00% | 44,33% | −0,33 đpt |
| Độ lệch Overall | 0 | 0 | 0 |
| Điểm ≥4 | 0 | 0 | 0 |
| Điểm 1 | 0 | 0 | 0 |

Theo quy ước ở mục 9.3 của [hướng dẫn](mock-review-guide.md), trung bình 3,00 nằm ở ranh giới. Vì thiếu người bảo vệ bài, quy tắc thận trọng hạ một bậc, nghiêng về loại. Điểm từng phiếu vẫn là Weak accept. Chênh lệch nhỏ ở P(accept) không cho phép dự báo kết quả thật.

## 4. Điểm mạnh chung

| Điều thuyết phục | Ai nêu |
|---|---|
| Nạp dữ liệu thật, thử mọi lựa chọn và đổi riêng từng trường đáp án. Ví dụ số 0 và chuỗi "0" cho thấy vì sao phải kiểm qua loader. | R1, R2, R3 |
| Tách thay mẫu số khỏi thay đáp án, báo cả lượt được và mất điểm, xử lý 21 câu viết lại và 10 đầu vào lệch. | R1, R2, R3 |
| Dựng lại điểm công khai. Qwen cho thấy thay đầu vào có thể đảo chiều chênh lệch tổng. HLE có can thiệp bật và tắt bộ lọc. | R1, R2, R3 với trọng tâm khác nhau |
| Nêu rõ phạm vi kiểm ngoại tuyến, phần phải tải lại và phần giữ riêng. | R1, R2, R3 |

## 5. Điểm yếu chung

| Vấn đề | Mức | Ai nêu |
|---|---|---|
| 100 câu Redux cùng phản ánh một quyết định đọc trường. Chưa có lần lặp độc lập trên cùng snapshot ở benchmark khác. | Major ở R1 | R1-W1, R2-W4, R3-W4 |
| Hai cache Lighteval đủ bộ cùng tác giả. LIMOPro chọn A 3.076 lần, B 9 lần. Random SFT chọn A 5.614 lần. Hai lượt EvalScope cùng 342 câu, chỉ gặp 5 câu thay khóa. | Major ở R1 | R1-W2, R2-W4, R3-W4 |
| 44 cặp HLE xuất phát cách nhau tối đa 17 câu. Cần phân biệt phán quyết ZenMux và chấm chữ cái, kiểm độ bền khi đổi bộ trích. | Major ở R2 | R1-W3, R2-W1, R3-W3 |
| Linter thiếu kiểm chứng độc lập, chưa tách AUTO/REVIEW theo loại thao tác. Dùng 270 cờ Redux thành yêu cầu xóa trên 7 bản tạo 1.890/2.611 yêu cầu. Đây là lựa chọn của quy trình. | Major ở R3 | R1-W5, R2-W2/W3, R3-W1/W2/W5 |
| Trong 47 Other, chỉ 5 có tệp được xác nhận sau bản sửa lỗi tải được, đều thuộc GSM8K. Cần nói rõ tập so sánh. | Minor | R1-W4 |
| Abstract dễ khiến người đọc gắn +0,38 với phần chỉ thay khóa. | Minor | R2-W5 |

## 6. Câu hỏi gộp

1. Các phán quyết gốc của ZenMux khớp với cách chấm chữ cái đến đâu? Khi tính lại mốc gốc, đổi bộ trích hoặc gom 42 cấu hình theo 24 tên model, bao nhiêu cặp còn đảo và top 10 có giữ nguyên?
2. Có lượt EvalScope đủ bộ với phản hồi và điểm công bố không? Có bao nhiêu trong 35 task ngoài MMLU thực sự cho phép hai cách đọc khóa trên cùng đầu vào?
3. Khi tách AUTO, REVIEW ghi được và thao tác xóa/đổi khóa, lỗi Hindi và Yoruba thuộc nhóm nào? Có kiểm chứng song ngữ độc lập cả trên ca đồng thuận và ca bỏ qua không?
4. Có thể dựng Bảng 22 và 25 từ nguồn công khai đến đâu? Cần thêm những liên kết, dự đoán, mặt nạ xóa, quy tắc chọn ngưỡng hay chi phí nào?

## 7. Việc có thể tăng điểm

1. Đối chiếu mốc gốc HLE và báo số cặp trùng nhau qua các bộ trích. Nếu chưa kiểm được, hạ vai trò kết luận về thứ hạng.
2. Tìm một lượt EvalScope công khai đủ bộ hoặc một ca thứ hai có hai bộ chấm nhận đáp án khác nhau trên cùng snapshot. Trong lúc đó, nêu rõ từng loại bằng chứng hiện có.
3. Tách đề xuất xóa của linter khỏi yêu cầu của nguồn. Báo độ phủ, sai sót và công kiểm tay theo loại thao tác, nhất là khi thiếu ID. Đo đánh đổi khi cố giữ tỷ lệ ghép nhầm dưới 5%.

## 8. Kiểm chứng các cờ

### 8.1 Xác nhận

**HLE, trang 7 và 26.** Ba phiếu đặt câu hỏi. Người tổng hợp tìm thấy hai phán quyết lệch khi kiểm mốc ban đầu sau khi chấm. Đây là phát hiện bổ sung, không gán cho reviewer như một lỗi họ đã chứng minh.

- [Mã kiểm](check-hle.py) dùng các tệp HLE đã ghim và ZenMux ZIP có SHA-256 bắt đầu FC6FFE70. Chạy từ worktree với Python 3.12, huggingface_hub và pyarrow ở chế độ ngoại tuyến. Trên 42 × 89 lượt, phán quyết lưu sẵn cho 285 lượt đúng, so chữ cái với khóa cũ cho 283. Có hai lượt lệch ở hai cấu hình, mỗi cấu hình một lượt. [Kết quả](check-hle.json)
- Trong release/reproduce/verify_hle.py dòng 88–94, gọi A là tổng đúng theo phán quyết ZenMux trên 2.158 câu, J là số đúng theo ZenMux ở 89 câu, O và N là số đúng theo chữ cái trên 89 câu với khóa gốc và khóa mới. Mã hiện tại so A với A − O + N. Phép này tái lập đúng 44 cặp, nhưng để giữ nguyên các câu còn lại và dùng cùng phép chấm chữ cái trong 89 câu, cần so A − J + O với A − J + N.
- Phép sau cho **43/861 cặp** đảo dấu nghiêm ngặt, bỏ qua hòa. 42 cặp chung, 2 cặp cũ mất đi, 1 cặp mới xuất hiện. Thứ tự top 10 theo cùng cách sắp xếp vẫn giữ nguyên. Biên tối đa ban đầu vẫn là 17 câu. Chênh lệch trung bình vẫn bằng 100 × (2.177 − 283) / (42 × 2.158) = **+2,0897 đpt**. Phép lọc Gold là đối chiếu riêng. Không cộng hai hiệu ứng.
- Chưa tính số cặp giữ nguyên qua hai bộ trích từ văn bản thô. Kiểm tra này chỉ đối chiếu mốc ban đầu cho bộ chữ cái đã lưu. Đề xuất thêm J và số bất đồng từng cấu hình vào bảng tái lập trước khi sửa con số trong bài.

**R3-C1, trang 17–19.** Chú thích Bảng 12 nói giữ nguyên khóa và lựa chọn. Mã sinh bảng lại tính cả trạng thái preserved và changed trong nhánh chung, rồi lấy phần nguyên của trung bình theo cấu hình. Hai dòng ProX cho (190 + 12) × 29 = 5.858, đúng tổng live 5.510 + 348 trong Bảng 15. Bảng 13 chỉ ghi 98,7% giữ khóa gốc trên 4.350 cặp không có khóa đề xuất ở nhóm này. Cần sửa mô tả cột và nêu riêng cách đếm Redux. Không thấy chênh ở tổng live. Xem artifact/code/make_tables.py dòng 107–114 và 130, manuscript/sections/tab_harness.tex dòng 36–37, 49, tab_families.tex dòng 15, tab_allcopies.tex dòng 36–37, 65.

### 8.2 Hợp lý

- R2-W5. Bảng 6 và B.6 cho +0,375 khi thay toàn bộ tập đáp án được nhận, +0,247 khi chỉ thay khóa đơn, bỏ virology và college chemistry. Abstract nên ghi rõ +0,38 thuộc phép đầu. Số học đúng. Xem manuscript/sections/00_abstract.tex dòng 2 và 06_results.tex dòng 100.
- R1-W3, R2-W1, R3-W3. Từ các tỷ lệ tròn ở B.2, lấy (58,00 − 7,65) × 89 / 2.158 và (28,17 − 4,71) × 89 / 2.158 cho khoảng +2,08 và +0,97 đpt. Đây là quy đổi để so độ nhạy theo cách trích câu trả lời. Các tỷ lệ gộp không xác định cặp nào còn đảo. Xem release/study/hle_graders.json và manuscript/sections/appendix_b_details.tex dòng 85–92.
- Cả ba góp ý về linter. B.8 tự nêu ca xóa nhầm Hindi và đổi sai lựa chọn Yoruba. Các số 2.596 và 2.385 đo độ khớp tham chiếu tự động. Chưa thể dùng chúng để tính xác suất AUTO an toàn.

### 8.3 Loại

Không có cờ cụ thể nào cần loại. R1 và R2 không ghi cờ trong phần Checkable issues. R3 ghi một cờ và đã xác nhận ở trên.

## 9. Đối chiếu vòng 17/12

| Cờ trước | Bản này |
|---|---|
| R1-C1 về 21 lựa chọn viết lại | Đã giới hạn điều kiện cùng lựa chọn vào phép so chính, trang 2. Bảng 3 ghi cách ước tính riêng. |
| R1-C2 về mẫu số MMLU | Chú thích Bảng 11 trang 13 xác định rõ 100 khóa đề xuất. |
| R3-C1 về bốn khóa dịch | Trang 17 chỉ rõ cả bốn ở nhóm Undoc., phù hợp Bảng 13. |

Bản mới đã có lượt công khai Lighteval đủ 5.700 câu và hai phép kiểm HLE. Câu hỏi của reviewer nay tập trung vào phía EvalScope và độ bền của thứ hạng HLE. R2 và R3 giảm Evaluation từ 4 xuống 3, với điểm yếu lớn lần lượt ở HLE và an toàn bản vá. Không thể gán biến động điểm cho riêng một chỉnh sửa.

## 10. Gợi ý trả lời và sửa theo thứ tự

| Ưu tiên | Cách xử lý |
|---|---|
| 1 · Mốc HLE | Đồng bộ mốc chấm, mã, ledger, kiểm thử và bài. Trình bày riêng 43 cặp theo chữ cái và 44 theo cách cộng chênh lệch vào điểm gốc nếu cần lưu lịch sử. |
| 2 · Độ nhạy HLE | Với từng cách trích, giữ nguyên 2.069 câu khác rồi so cả hai khóa trên 89 câu. Báo giao các cặp đảo, top 10, hòa và biên điểm. Nếu thiếu dữ liệu, chỉ giữ kết luận về điểm trung bình trong thân bài. |
| 3 · Lỗi diễn đạt | Chỉnh Bảng 12 ở cả mã sinh và TeX. Gọi tên rõ hiệu ứng kết hợp trong abstract. |
| 4 · Thực tế sử dụng | Dùng LIMOPro để chứng minh có thể dựng lại một điểm thật. Nêu số +0,51 là kết quả áp quy tắc khác trên lựa chọn đã lưu. Đặt giới hạn một nguồn và mẫu EvalScope cạnh kết quả. |
| 5 · Công cụ phụ | Duy trì phạm vi tìm ứng viên, báo riêng số thao tác REVIEW ghi được, yêu cầu xóa do lựa chọn của công cụ và trường hợp không chắc. |

## Tệp gốc

[Manifest](manifest.json) · [PDF đã chấm](submitted.pdf) · [PDF sạch](clean.pdf) · [Văn bản](paper.txt) · [Brief 1](brief-r1.txt) · [Brief 2](brief-r2.txt) · [Brief 3](brief-r3.txt) · [Phiếu 1](a1.md) · [Phiếu 2](a2.md) · [Phiếu 3](a3.md) · [Điểm](scores.json) · [Vòng trước](previous.json) · [Chênh lệch](comparison.json) · [Kiểm Bảng 17](check-public.py) · [Kiểm HLE](check-hle.py).

Chạy python compare.py trong thư mục báo cáo để kiểm cấu trúc, tính lại điểm và chênh lệch bằng score.py. Nguồn so sánh trong repo là deliverables/review-2026-12-17-1626-astra-f2563f0c. Các phiên chỉ chấm bản FC510AFD. Bản thảo và bộ tái lập trong worktree giữ nguyên.
