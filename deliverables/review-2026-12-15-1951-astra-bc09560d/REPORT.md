# Chấm thử ERRATA với GPT‑6.3 Astra

**Overall 3,00/5 · Weak accept.** R1, R2 và R3 đều cho 3. Cả ba cho Presentation 4/5. P(accept) mô phỏng trung bình 40,7%. [Điểm và metadata](results.json)

Bản chấm gồm 46 trang, PDF SHA-256 bắt đầu `BC09560D`, main `3f2449f` cùng các chỉnh sửa cục bộ đã có từ vòng Sonnet. [PDF](submitted.pdf) · [Manifest](manifest.json)

## 1. Cách chấm

Ba phiên độc lập dùng GPT‑6.3 Astra ở effort xhigh, cùng rubric, hồ sơ và hiệu chỉnh 20% giả định của vòng Sonnet. Nhiệt độ và chi phí không hiển thị. Chấm mù trên văn bản `pdftotext` từ PDF đã bỏ số dòng ở bản sao. Cả PDF gốc, PDF bỏ số dòng, văn bản trích và file hướng dẫn khớp SHA‑256 vòng Sonnet. Brief chỉ đổi đường dẫn văn bản. Người chấm thấy chữ và bảng trích, còn các hình chỉ có chú thích và phần chữ trích được. Giữ thân bài 8 trang, Limitations trang 9, References trang 10. [Kiểm độ phủ](read-coverage.json) · [Kiểm định dạng](format-checks.json)

Nhật ký điều chỉnh. Cấu hình khởi chạy đầu tiên báo Windows `os error 33` vì một tệp đang bị khóa, nhưng thông báo không nêu đường dẫn. Đổi sang cấu hình Codex khác, giữ nguyên model và effort. Một số đầu ra đọc dài bị rút gọn. Đối chiếu bản ghi thực sự trả về cho từng phiên xác nhận đủ 46 mốc trang và toàn bộ 28.574 đơn vị tách theo khoảng trắng. Cỡ khối đọc thực tế khác giữa các phiên. Ba review được lưu nguyên văn.

## 2. Điểm từng reviewer

| Thang | R1 · benchmark | R2 · phương pháp | R3 · người dùng kết quả |
|---|---:|---:|---:|
| Overall | 3 | 3 | 3 |
| Expertise | 4 | 4 | 4 |
| Novelty | 3 | 3 | 3 |
| Technical Soundness | 4 | 4 | 4 |
| Evaluation | 4 | 4 | 4 |
| Presentation | 4 | 4 | 4 |
| Relevance to ACL | 5 | 5 | 5 |
| P(accept) | 39% | 43% | 40% |

## 3. Điểm tổng hợp

| Thang | Astra | Sonnet, cùng PDF | Chênh |
|---|---:|---:|---:|
| Overall | 3,00 | 2,67 | +0,33 |
| Overall theo expertise | 3,00 | 2,60 | +0,40 |
| Expertise | 4,00 | 3,33 | +0,67 |
| Novelty | 3,00 | 3,00 | 0 |
| Technical Soundness | 4,00 | 3,33 | +0,67 |
| Evaluation | 4,00 | 3,00 | +1,00 |
| Presentation | 4,00 | 2,00 | +2,00 |
| Relevance to ACL | 5,00 | 4,00 | +1,00 |
| P(accept) | 40,7% | 30,0% | +10,7 điểm phần trăm |
| Max − min Overall | 0 | 1 | −1 |
| Số reviewer ≥4 | 0 | 0 | 0 |
| Số reviewer =1 | 0 | 0 | 0 |

PDF và rubric giống nhau. Chênh lệch phản ánh hai panel mô phỏng trên cùng đầu vào và có thể chịu biến thiên giữa các lượt. Theo heuristic của hướng dẫn, cả hai đứng ở vùng ranh giới trước khi hạ bậc do không có reviewer sẵn sàng bảo vệ bài. Điểm Astra vòng 49 trang là 3,00 Overall và 3,00 Presentation. [Sonnet cùng PDF](../mock-review-2026-12-15-sonnet/results.json) · [Astra bản 49 trang](../mock-review-2026-12-15/results.json)

## 4. Điểm mạnh chung

| Điểm mạnh | Ai nêu |
|---|---|
| Tách rõ câu nào được chấm và đáp án nào được nhận. Probe native A–D làm rõ chỗ bộ nạp và grader xử lý khác nhau. | R1, R2, R3 |
| Giữ dự đoán cố định, tách tác động của mẫu số và tiêu chí tính điểm, theo dõi cả lượt thêm và mất điểm. | R1, R2, R3 |
| Tái lập điểm từ log công khai và kiểm độ nhạy nhiều hướng giúp xác định phạm vi có bằng chứng. | R1, R2, R3 |

## 5. Điểm yếu chung

| Điểm yếu | Mức | Ai nêu |
|---|---|---|
| Chưa đủ trường hợp độc lập để biết khác biệt chính sách làm thay đổi điểm ngoài thực tế thường xuyên hoặc lớn tới đâu. Hai lượt EvalScope chia sẻ 342 câu và năm khóa đổi. HELM và GSM8K cho phép chấm lại trên phản hồi thật, còn các thay đổi chính sách ở đó là hồi cứu. | MAJOR R1–R2, MINOR R3 | R1-W1, R2-W1, R3-W5 |
| Patch đa ngôn ngữ thiếu tham chiếu độc lập. Các phương pháp dùng chung ID/vị trí/embedding. CLI mặc định 0,62 khác 0,65 trong đánh giá, có ca xóa nhầm và đầu ra chứa edit REVIEW. | MAJOR R3, MINOR R1–R2 | R1-W4/W5, R2-W4, R3-W1/W2/W3 |
| Dương tính trong 47 Other yếu về quy nguồn. ProX kế thừa cả ba khóa khớp. Ca Arabic phụ thuộc nối embedding và đổi thứ tự option. Mẫu 12 bản có file mới gộp năm ca sửa lỗi GSM8K và bảy hậu bản, trong đó một số thay đổi chỉ có loại câu. | MINOR | R1-W2/W4, R2-W3, R3-W4 |
| Phần target gộp đổi khóa với mở rộng tập đáp án, gồm fallback trên bốn annotation văn xuôi. Reviewer muốn phân rã dấu theo model và chạy độ nhạy kết hợp virology và fallback. | MINOR | R1-W3, R2-W2 |
| Một số kiểm phụ dùng giả định hoặc đầu vào riêng. Cần phân biệt kiểm số liệu từ ledger với tái dựng patch đa ngôn ngữ hay các phép thống kê CLEAN từ nguồn. | MINOR | R2-W5, R3-W6 |

## 6. Câu hỏi cho tác giả

1. Có ví dụ công khai độc lập, nhiều câu được sửa hơn hoặc cả benchmark, cho phép tái dựng hai cách chấm trên cùng phản hồi không? Bao nhiêu báo cáo có đủ provenance để làm việc này?
2. Trên hai panel, bao nhiêu model tăng, giảm hoặc hòa khi chỉ thay 100 khóa đơn? Kết quả thay thế nào giữ được khi đồng thời bỏ virology và fallback?
3. Trong năm bản GSM8K có file sau đính chính, bao nhiêu khóa thay được giữ, nối đáng tin và liên quan đến task công khai? Hai ca Arabic và Russian có thể xác minh trực tiếp từ nội dung và lựa chọn không?
4. Có thể kiểm mù song ngữ, báo lỗi và hoãn theo từng ngôn ngữ ở đúng CLI rồi so với ID-first có căn chỉnh và kiểm nội dung không?
5. Khi tính placebo CLEAN, mẫu được lấy như thế nào và giá trị nào là chênh lệch trên tập gốc so với trung bình bootstrap?

## 7. Việc giúp tăng điểm

1. Bổ sung lượt công khai độc lập hoặc native replay với phản hồi thực, giữ rõ khác biệt giữa prompt, extraction, tập câu và đáp án nhận điểm.
2. Tách replacement-only và mở rộng acceptance ngay cạnh kết quả chính. Làm rõ 342 câu thuộc cùng một cấu hình. Bảo toàn cách diễn giải mô tả cho cả hai panel.
3. Nếu linter tiếp tục được đánh giá như một đóng góp thực hành, kiểm đúng CLI, chấm mù patch theo ngôn ngữ và nói rõ edit nào cần duyệt. Ở census, đưa mẫu số linkable và tách inherited khỏi match theo embedding.

## 8. Lỗi kiểm được

### 8.1 Xác nhận

| Cờ | Trang | Đối chiếu |
|---|---:|---|
| R1-C2, R2-C2, R3-C1 | 33 | Bài báo kết quả theo subset-aware rule mà chưa đưa định nghĩa thao tác. Code đánh dấu một kết quả dương tính kiểu omission-only trong MMLU là không xác định nếu không có khóa được chuyển và số khóa kỳ vọng còn lại dưới 5 khi loại không nhắm mục tiêu. Nên ghi cả điều kiện và tính thăm dò. <file path="manuscript/sections/appendix_c_lineage.tex" lines="25-26" /> <file path="artifact/code/final_consolidation.py" lines="105-129" /> |

### 8.2 Hợp lý

| Cờ | Đối chiếu |
|---|---|
| R1-C1 | “formula-positive” thiếu liên kết trực tiếp ở §C. Phụ lục A đã mô tả quy tắc cũ, gồm ngưỡng vượt quá một nửa. Số 1/115 là số dưới quy tắc đó trước phân loại subset-aware. <file path="manuscript/sections/appendix_c_lineage.tex" lines="25-26" /> <file path="manuscript/sections/appendix_a_copies.tex" lines="19-23" /> |
| R2-C1 | **14 − 10,185 = 3,815** là chênh trên tập gốc. **3,869** là trung bình chênh theo 1.000 resample cụm môn, làm tròn **3,9**. Phép placebo CLEAN trong bootstrap loại vị trí unflagged ghép theo decile độ khó. Bài cần giải thích estimator và ghi rõ placebo đó là loại câu. <file path="artifact/code/bounds_r6.py" lines="56-90" /> <file path="manuscript/sections/appendix_b_details.tex" lines="98-103" /> |
| R3-C2 | Table 29 không liệt kê bảy giá trị đọc lại. Verifier đọc hai số Constant-A, hai cực đại full MMLU và mức virology. README xác định hai hàng cơ hội 1/44 và 1/38. Thêm trỏ trực tiếp vào release giúp độc giả biết chính xác phần nào được kiểm và phần nào chỉ được đọc lại. <file path="release/reproduce/verify_study.py" lines="244-278" /> <file path="release/README.md" lines="86-98" /> |

### 8.3 Loại

Không loại toàn bộ cờ nào. Đã loại cách hiểu 3,9 là lỗi phép trừ, vì 3,9 thuộc estimator khác.

Kiểm riêng nhận xét R2-W2. Từ các mask có 22 item nhận thêm một chữ, 3 nhận thêm hai, 5 nhận thêm ba, tổng 43. Nếu chọn đều A–D, thêm kỳ vọng 10,75 lượt đúng hoặc **0,189 điểm phần trăm** trên 5.679 mục, so với **0,1585** quan sát từ mở rộng acceptance. Điều này định lượng tác động cơ học của quy tắc chấm trong ví dụ. <file path="release/study/redux_alignment.csv" /> <file path="manuscript/sections/06_results.tex" />

## 9. So với vòng Sonnet trên cùng PDF

| Nhận xét Sonnet | Astra |
|---|---|
| Presentation 2/5 cả ba, bị dàn rộng | Presentation 4/5 cả ba. Astra ít xem bố cục tổng thể là điểm chặn. Vẫn cần làm rõ mối liên hệ giữa nội dung chính, phương pháp patch và tầng tái lập. |
| Thiếu native end-to-end với model hiện tại | Vẫn hiện diện. Astra thêm lựa chọn khác là bằng chứng công khai độc lập có provenance đủ và nhiều khóa sửa hơn. |
| Abstract gọi +3.004 là “correct answers”, thiếu đơn vị cặp model–câu | Sonnet đã phát hiện và câu đó vẫn có trong PDF. Astra không lặp lại dưới dạng cờ cụ thể, nhưng đặt câu hỏi về cơ chế nhận thêm credit. |
| Census và patch vượt sức nặng bằng chứng | Cả hai panel nêu. R3 Astra coi tham chiếu cộng với chênh ngưỡng CLI là hai điểm yếu lớn. |
| Cờ mới | Định nghĩa subset-aware thiếu, estimator 3,9 cần giải thích và bảy giá trị đọc lại cần được chỉ tên. |

## 10. Gợi ý cho bản sửa

| Phê bình | Việc cần làm |
|---|---|
| Mức độ thực tế | Đặt một lượt native hiện đại hoặc kết quả công khai độc lập ngay cạnh phân tích cố định dự đoán. Hiện 342 câu là chung cho hai model. |
| Đánh đồng nhận credit với đúng nghĩa | Sửa abstract theo đơn vị grading decisions, sau đó trình bày rõ kết quả riêng khóa đơn và tập đáp án mở rộng. |
| Linter kéo bài ra khỏi trọng tâm | Giữ vai trò kiểm tra ứng viên. Đưa điều kiện abstain, default/frozen và scope của reference vào tài liệu tool hoặc một đoạn ngắn với liên kết rõ. |
| Thiếu định nghĩa và đường tái lập | Gắn §C với quy tắc lịch sử, định nghĩa minimum-survivor ngay khi dùng, mô tả bootstrap và liệt kê các số đọc lại trong bảng tái lập. |

## Phụ lục. Tệp gốc

- Review nguyên văn [R1](review-r1.md), [R2](review-r2.md), [R3](review-r3.md). Brief [R1](brief-r1.txt), [R2](brief-r2.txt), [R3](brief-r3.txt).
- [Hướng dẫn](review-guidelines.md), [PDF sạch](clean.pdf), [văn bản 46 trang](paper.txt), [kết quả JSON](results.json), [kiểm độ phủ](read-coverage.json), [kiểm định dạng](format-checks.json).
- [Kiểm PDF, tái lập công khai và ZIP cùng snapshot ở vòng Sonnet](../mock-review-2026-12-15-sonnet/verification.json). Ở vòng Astra kiểm lại manifest 85 tệp và 261 ô/macro lineage, cả hai exit 0. <file path="release/manifest.json" /> <file path="analyses/lineage-audit/refresh.py" />
