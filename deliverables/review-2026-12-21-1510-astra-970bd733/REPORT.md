# Chấm thử ACL 2027 · From Published Corrections to Grading Decisions in NLP Benchmarks

21/12/2026 · PDF **970BD733**, 41 trang. **Ba phiếu 3/5, trung bình 3,00 (Weak Accept). P(accept) chủ quan 42,0%.** Cả ba reviewer đánh giá cao kiểm tra cơ chế Redux và cùng hỏi phạm vi phát hiện ngoài Redux. 0/3 phiếu ở mức 4 trở lên.

## 1. Cách chấm

Ba phiên GPT‑6.3 Astra xhigh, ngữ cảnh riêng, dùng hồ sơ chuyên gia benchmark, người kiểm phương pháp và người làm hạ tầng đánh giá đa ngôn ngữ. Chỉ cấp brief và văn bản của PDF. Giữ thang mô phỏng ACL main và giả định hiệu chỉnh 20% như vòng Astra 0930F9BD. [Form ARR hiện hành](https://aclrollingreview.org/reviewform) dùng thang đánh giá khác, trong đó điểm 3 là Findings. Mốc so sánh giữa hai lần dùng cùng model, effort, rubric và hồ sơ. Hai lần dùng cách khởi chạy khác nhau và có ba phiếu mỗi lần. Chênh lệch nhỏ chỉ là mô tả, khó quy cho bản sửa.

Dựng lại PDF review khớp từng byte bản 970BD733. Đổi tùy chọn ACL sang final trong bản sao để bỏ số dòng, giữ 41 trang và Limitations ở trang 9. Tách bằng pdftotext từ MiKTeX. Kiểm từng trang và ranh giới, có ghép chữ khác ở trang 40 do trích xuất. Reviewer thấy văn bản, bảng trích và caption. Người tổng hợp đối chiếu Bảng 4, trang 8 và các cờ với nguồn. Nhật ký công cụ có đủ 1–5.499 dòng cho cả ba reviewer, không có đoạn bị cắt. Lần khởi chạy đầu dừng vì hết credits, không cho ra phiếu. Lượt hoàn tất dùng cấu hình Codex hiện tại với cùng model và effort. Chi phí và seed không có trong kết quả.

## 2. Điểm từng giám khảo

| Thang | R1 Benchmark | R2 Phương pháp | R3 Hạ tầng |
|---|---:|---:|---:|
| Overall merit | 3 | 3 | 3 |
| Expertise | 4 | 4 | 4 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 4 | 4 | 4 |
| Evaluation | 4 | 4 | 4 |
| Presentation | 4 | 4 | 4 |
| Relevance to ACL | 5 | 5 | 5 |
| P(accept) chủ quan | 46% | 43% | 37% |

## 3. Điểm tổng hợp

| Thang | 970BD733 | 0930F9BD | Chênh |
|---|---:|---:|---:|
| Overall / theo expertise | 3,00 | 3,00 | 0 |
| Expertise | 4,00 | 4,00 | 0 |
| Novelty | 3,00 | 3,00 | 0 |
| Technical soundness | 4,00 | 4,00 | 0 |
| Evaluation | 4,00 | 3,67 | +0,33 |
| Presentation | 4,00 | 4,00 | 0 |
| Relevance | 5,00 | 5,00 | 0 |
| P(accept) | 42,0% | 39,7% | +2,3 điểm % |
| Độ lệch Overall | 0 | 0 | 0 |
| Số người chấm ≥4 | 0 | 0 | 0 |
| Số người chấm 1 | 0 | 0 | 0 |

Ba phiếu đồng thuận Weak Accept. Theo heuristic nội bộ, trung bình nằm trong vùng ranh giới trước khi hạ bậc vì thiếu champion. Việc hạ bậc là quy ước của workflow tổng hợp. Con số P(accept) là mức nghiêng chủ quan của reviewer mô phỏng.

## 4. Điểm mạnh chung

- **R1/R2/R3** đồng ý rằng kiểm loader và scorer gốc, thử đủ A–D và can thiệp từng trường đáp án xác định cơ chế Redux. Ví dụ số 0 và chuỗi “0” cho thấy giá trị của việc chạy qua chính loader.
- **R1/R2/R3** đánh giá cao thiết kế giữ dự đoán cố định, tách câu bị loại khỏi câu bị từ chối, đối chứng trên 5.330 câu và phân rã lượt thêm/mất điểm.
- **R1/R2/R3** ghi nhận manifest là tài nguyên hữu ích và bài có trình bày phạm vi tái lập. Các phép kiểm HLE, MMLU-Pro và LoCoMo hỗ trợ các cơ chế riêng.

## 5. Điểm yếu chung

| Ưu tiên | Nhận xét | Reviewer |
|---|---|---|
| 1 | Cùng snapshot nhưng chấm khác vì trường sửa mới thấy trên Redux. Trong 9 cặp lưu được, 4 cặp đối chiếu cùng dữ liệu và 2 cặp thử chấm có kiểm soát. Chưa có mẫu số của những task có cơ hội thực sự chọn giữa hai trường. | Major 3/3 |
| 2 | Linter thiếu kiểm độc lập cho bản vá dịch. Tham chiếu trùng bằng chứng với baseline ID. Bảng 23 gộp AUTO/REVIEW và loại thao tác. Chế độ mặc định chỉ báo cáo, song chế độ ghi file còn ghi các REVIEW khả thi. | Major R3, minor R1/R2 |
| 3 | Phạm vi chạy công khai Redux còn hẹp. Hai lượt đủ bộ Lighteval cùng một tác giả, một lượt chọn A ở 5.614 câu. EvalScope chỉ cùng một tập 342 câu với năm thay khóa. | Minor R1/R3 |
| 4 | Chi phí log trace, tạo manifest và dùng linter cho một task mới chưa được đo rõ. | Minor R1/R2/R3 |
| 5 | Kết quả đảo hạng nhạy với hòa likelihood. HLE phụ thuộc cách trích lựa chọn. Phép hoán vị Redux chưa giữ đồng thời môn và khóa gốc. | Minor R1/R2 |

## 6. Câu hỏi gộp

1. Có thể định nghĩa tập task thực sự đọc được hai trường khóa và kiểm toàn bộ tập đó không?
2. Có lượt EvalScope độc lập đủ bộ hoặc thêm mẫu có khả năng đại diện hơn không?
3. Chi phí và số bất đồng bắt được khi dùng manifest cho phiên bản khác hoặc task mới là bao nhiêu?
4. AUTO và REVIEW có tỷ lệ lỗi riêng thế nào theo relabel và deletion? Có mẫu kiểm song ngữ độc lập không?
5. Nếu hoán vị trong cùng môn và khóa gốc thì còn bao nhiêu câu đổi được? Trích lựa chọn HLE có sử dụng khóa gốc không?

## 7. Điều có thể nâng điểm

1. Thêm một ca thứ hai cùng snapshot hoặc lập một tập cơ hội có tiêu chí rõ và chạy native từng cặp đủ điều kiện. Báo cả kết quả âm.
2. Cho thấy manifest bắt được ba verdict khác giữa hai phiên bản EvalScope đã đo và ghi chi phí thực hiện. Dùng thêm một archive đầy đủ và độc lập nếu có.
3. Kiểm bản vá theo trạng thái và loại thao tác với một mẫu kiểm song ngữ. Nếu giữ tính năng ghi bản vá, cho maintainer thấy rõ phạm vi rủi ro khi ghi REVIEW.

## 8. Kiểm chứng các cờ

### Xác nhận

- **R3 C1, trang 8 và 39.** §7 nói bảng dẫn tới bằng chứng và lệnh cho từng phép so, nhưng Bảng 27 chỉ có trường JSON offline và thiếu dòng cho lượt replay HELM GPT‑4o đủ 5.700 câu. Appendix B.1 và release/PUBLIC.md vẫn có bằng chứng và cách kiểm. Phạm vi lỗi là chỉ dẫn giữa các phần. Nguồn manuscript/sections/08_discussion.tex và appendix_e_terms.tex.
- **Đảo hạng.** Appendix B.7 xác nhận 0/8 cặp gốc còn đảo khi lấy cực đại cuối, 2/8 khi chia đều. Main đã nói độ nhạy, chưa nói độ trùng cặp thấp. Nguồn manuscript/sections/appendix_b_details.tex.
- **Linter.** Appendix B.8 mô tả writable REVIEW và ba ví dụ sai ở Ý, Yoruba và Hindi. Table 23 dùng tham chiếu tự động. Appendix C có kiểm tra khi xóa đối tác với tỷ lệ nối sai vượt 5%. Đây là giới hạn đã công bố, tập trung vào công cụ phụ.

### Hợp lý

- Scope của RQ1, mức đại diện của hai nhóm log Redux, chi phí vận hành manifest, hoán vị theo môn và độ nhạy extraction HLE là giới hạn về bằng chứng. R2 hỏi liệu judge ZenMux nhìn thấy khóa cũ khi trích hay không. Paper chưa có thông tin đủ để kết luận judge bị thiên lệch.
- “Keep 575 verified” ở Bảng 1 và cặp số “+1.03, +0.65” trong §5.3 vẫn có thể ghi rõ hơn. §6, B.2 và B.6 cung cấp nghĩa hoặc kết quả chi tiết. Chưa thấy sai số lượng hoặc phép tính tại hai chỗ này.

### Loại

- Không quy thành thiếu lệnh tái lập HELM cho toàn bộ kit. release/PUBLIC.md ghi lệnh và cửa sổ bằng chứng. Lỗi đã xác nhận nằm ở Bảng 27 và câu dẫn.
- Không quy kết việc chưa xác minh độc lập khóa sửa là lỗi của phép tính chênh lệch điểm. Các phép đo sử dụng những khóa grader thực sự chấp nhận.

## 9. So với lượt trước

| Cờ vòng Astra 0930F9BD | 970BD733 |
|---|---|
| Bảng 1 gộp 100 thay khóa với 30 đa đáp án, dùng điểm Pro đã làm tròn | Đã tách +0,61 và +0,16. GPT-4o Pro được ghi +0,06. |
| HLE lọc và LoCoMo chưa phân biệt số loader với phép replay | Tập văn bản 2.158 → 575 và fixed verdict rõ ở §6. LoCoMo ghi ba archive khác và mốc bỏ từng hội thoại. |
| Thiếu phạm vi tìm benchmark thứ hai | Đã ghi 9 cặp có hồ sơ, 4 đối chiếu cùng dữ liệu, 2 chạy scorer. Chưa có tập cơ hội với mẫu số lịch sử. |
| Tái lập và phiếu model | Manifest và đường chạy mặc định được reviewer ghi nhận. Kiểm từ ZIP trong phiên sửa đã cho kết quả giống từng byte khi bỏ hai tệp phiếu. |
| Linter | Vẫn thiếu độ tin cậy riêng theo AUTO/REVIEW. |
| Kiểm xếp hạng | Vai trò đã giảm. Hai reviewer muốn nêu cụ thể 0/8 cặp. |

Vòng Sonnet 104FFEE8 dùng model khác, nên điểm của nó chỉ dùng làm bối cảnh.

## 10. Nhận định của người tổng hợp

**Điểm đọc nội bộ độc lập với điểm panel: 3/5 (Weak accept).** Điểm mạnh nhất là kiểm trên các grader gốc và chỉnh riêng trường khóa cũ/khóa sửa, giữ prompt và lựa chọn. Số +0,77 điểm là hiệu ứng theo quy tắc chấm trên 5.679 câu, có đối chứng 5.330 câu và phân rã +0,61 khóa đơn, +0,16 nhiều đích. Mức độ quan trọng thực tế bị giới hạn bởi dữ liệu replay và mức tập trung ở hai môn. Số trong Bảng 1 đã rõ hơn vòng 0930F9BD. Vẫn cần nói rõ “575 verified” là 575 câu văn bản thuộc Gold và đặt nhãn cho cặp số +1,03/+0,65 ở §5.3. Manifest và quy trình chạy thiếu phiếu đã kiểm từ bản phát hành cùng phiên bản. RQ1 còn một ca Redux về chênh lệch đáp án trên snapshot giống hệt. RQ2 có nhiều kiểm tra với đầu ra giữ nguyên nhưng số lần chạy theo thiết lập mặc định được phục hồi còn ít. Điểm này không đưa vào bảng tổng hợp.

**Nếu chọn một việc cho bản sau**, mình sẽ ưu tiên tập task có cơ hội dùng hai khóa và so trực tiếp trên dữ liệu đã ghim. Việc này tác động đúng điểm Major cả ba cùng nêu. Sửa Bảng 27 và hai nhãn còn mơ hồ là việc nhỏ làm giảm ma sát khi đọc.

## Tệp gốc

[Reviewer A](a1.md), [Reviewer B](a2.md), [Reviewer C](a3.md), [điểm](scores.json), [manifest](manifest.json), [văn bản](paper.txt), brief [A](brief-r1.txt), [B](brief-r2.txt), [C](brief-r3.txt), nhật ký phạm vi đọc [A](coverage-a1.json), [B](coverage-a2.json), [C](coverage-a3.json).

