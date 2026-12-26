# Chấm thử ERRATA theo thang mô phỏng ACL 2027 · 16/12/2026

**Cả ba cho 3/5 (Weak accept).** Overall tăng từ 2,67 lên 3,00. Cả ba đều nâng Presentation từ 2 lên 3. Vẫn chưa có ai sẵn sàng bảo vệ bài ở mức 4. P(accept) mô phỏng giữ ở 30%.

Theo mình, phần đáng giữ nhất là phép đối chiếu trên cùng một dự đoán. Các reviewer tin kết quả này. Họ còn phân vân về quy mô ảnh hưởng trong đánh giá thực tế và độ tin cậy của phần kiểm kê, nhất là khi bài giới thiệu công cụ như một đóng góp.


## 1. Cách chấm

Mình chốt [bản nộp 34 trang](submitted.pdf) tại nhánh main, HEAD 3f2449f có sửa đổi cục bộ. Mã băm PDF bắt đầu bằng D9FE2A86. Dựng lại bằng latexmk từ bản sao nguồn cho tệp trùng từng byte. Trên bản sao, chỉ thay tùy chọn ACL review bằng final để bỏ số dòng. Cả hai bản đều kết thúc thân bài ở trang 8, Limitations ở trang 9, References ở trang 10. [Danh sách nguồn và SHA-256](manifest.json)

Theo [hướng dẫn chấm](review-guidelines.md), mình trích từng trang bằng pdftotext thay cho markitdown để đọc hai cột. Reviewer nhận văn bản 4.502 dòng có 34 mốc trang, không được xem hình, ZIP, repo hay điểm cũ. Ba tiến trình Claude chạy song song trong ba thư mục riêng, mỗi tiến trình chỉ dùng Read. Từng lượt đọc đủ 23 khối, mỗi khối tối đa 200 dòng. [Kiểm tra lượt đọc](completion-checks.json)

**Nhật ký điều chỉnh ngày 16/12.** File hướng dẫn trùng bản 15/12. Máy không có lane C. Trình khởi chạy ban đầu lỗi liên kết cấu hình qua hai ổ đĩa trước khi đọc bài. Mình chuyển sang CLI trên tài khoản hiện có, giống vòng Sonnet trước. Dùng alias sonnet, xác nhận claude-sonnet-5-5, effort xhigh. Không có thông số nhiệt độ do CLI báo. Giữ nguyên ba hồ sơ và brief so với vòng 15/12, chỉ thay đường dẫn, số trang và số dòng. Hồ sơ phương pháp vẫn nhắc CLEAN đã bỏ. Reviewer có thể chú ý tới chủ đề cũ. Giả định 20% dùng để hiệu chỉnh. Điểm 1–5 và P(accept) chỉ dùng trong mô phỏng, không đại diện quyết định chính thức của ACL.

Mình tự đọc toàn bài, kiểm lại các cờ từ nguồn và số liệu, không tính điểm người tổng hợp. [Kết quả kiểm ngoại tuyến](verify-study.json) và [phép tính bổ sung](coordinator-checks.json) dựa trên các bảng trong worktree, không chạy lại model của paper hay tải lại toàn bộ dự đoán từ bên thứ ba.

Ba tóm tắt đầu tiên đều vượt 5 câu. Mình gọi lại đúng Sonnet cho phần này theo mục 7, mỗi lần dùng riêng tóm tắt gốc của reviewer, yêu cầu bốn câu và phân biệt bản đã lọc. Đã bỏ lời dẫn trước điểm của R1 trong bản định dạng. Giữ bản gốc riêng, kiểm điểm và toàn bộ phần từ Strengths khớp nguyên văn. [Nhật ký định dạng](format-retry.json). CLI báo 2,81 USD cho ba bài chấm và 0,13 USD cho định dạng, tổng theo số chưa làm tròn là 2,93 USD. Đây là ước tính của CLI.


## 2. Điểm từng giám khảo

| Thang | R1 · Đánh giá NLP | R2 · Phương pháp | R3 · Hạ tầng đa ngữ |
|---|---:|---:|---:|
| Overall merit | 3 | 3 | 3 |
| Expertise | 4 | 3 | 4 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 4 | 3 | 3 |
| Evaluation | 3 | 3 | 3 |
| Presentation | 3 | 3 | 3 |
| Relevance to ACL | 4 | 4 | 4 |
| P(accept) | 30% | 30% | 30% |

## 3. Điểm tổng hợp

| Thang | 16/12 · 34 trang | 15/12 · 46 trang | Δ |
|---|---:|---:|---:|
| Overall merit | 3 | 2,67 | +0,33 |
| Expertise | 3,67 | 3,33 | +0,33 |
| Novelty | 3 | 3 | 0 |
| Technical soundness | 3,33 | 3,33 | 0 |
| Evaluation | 3 | 3 | 0 |
| Presentation | 3 | 2 | +1 |
| Relevance to ACL | 4 | 4 | 0 |
| P(accept) | 30% | 30% | 0 đpt |
| Overall theo expertise | 3 | 2,60 | +0,40 |
| Độ lệch Overall | 0 | 1 | -1 |
| Reviewer ≥ 4 | 0 | 0 | 0 |
| Reviewer = 1 | 0 | 0 | 0 |

Theo mục 9.3, 3,00 thuộc vùng ranh giới. Vì không có ai đạt 4, quy tắc hạ một bậc cho kết luận **nghiêng về bị loại ở vòng đầu**. Ba phiên cùng model mô phỏng ba góc nhìn. Mức đồng thuận cao không cho biết xác suất được ACL nhận. R1 tăng 2 → 3. R2 và R3 giữ 3. Technical soundness trung bình đứng yên vì R1 tăng 3 → 4 còn R3 giảm 4 → 3.

## 4. Điểm mạnh chung

| Điều reviewer thấy thuyết phục | Ai nêu |
|---|---|
| Truy vết từng câu, thử cả bốn đáp án, sửa từng trường và kiểm tra kiểu dữ liệu 0. Phép thử phát hiện điều đọc riêng mã adapter sẽ bỏ sót. | R1 S1, R2 S2, R3 S1 |
| Tách lọc câu và đổi đáp án trên dự đoán cố định. Tổng điểm có thể che giấu rất nhiều lượt đổi phán quyết. | R1 S2, R2 S1, R3 S2 |
| Kiểm tra độ nhạy theo môn, họ model, xử lý hòa, dữ liệu lệch và panel bổ sung. | R1 S3, R2 S3, R3 S3 |
| Qwen cho thấy chênh lệch điểm tổng có thể trái dấu với tác động riêng của quy tắc chấm. | R1 S5, R2 S4, R3 S2 |
| Mẫu báo cáo đầu vào chấm điểm và các tầng tái lập hữu ích. | R1 S5, R2 S5, R3 S4 |

## 5. Điểm yếu chung

| # | Nhận xét sau đối chiếu | Mức do reviewer gán | Ai nêu |
|---|---|---|---|
| 1 | Hai panel cùng dùng dự đoán five-shot lịch sử. Qwen chỉ có một checkpoint, chỉ chọn A–D. GSM8K và MMLU-Pro minh họa các cơ chế liên quan. Chưa có bằng chứng một kết luận công bố bị đảo do đổi quy tắc chấm. | Major cả ba | R1 W1–2, R2 W5, R3 W1 |
| 2 | Người đọc phải tự ghép nhiều mẫu số trong census. Ngày lập kho không đo mức tiếp xúc với bản sửa. Kết quả phụ thuộc cách ghép bản dịch và phạm vi loại trừ. | Major R1, R2. Minor R3 | R1 W3, R2 W4, R3 W3/W6 |
| 3 | Hai cách ghép và tham chiếu tự động dùng chung một phần bằng chứng. Hồ sơ lỗi Hindi, Yoruba và lệch nghĩa tiếng Ý chưa đủ để kết luận độ chính xác khi dùng thực tế. | Major R3. Minor R1, R2 | R1 W5, R2 W7, R3 W2 |
| 4 | Trung bình nhạy với cách cân họ model và môn virology. Đảo hạng xảy ra trên biên nhỏ và đổi theo cách xử lý hòa. | Major R2. Minor R1, R3 | R1 W4, R2 W1–2/W6, R3 W4 |
| 5 | Mức tăng gộp bao gồm thay khóa và mở rộng tập đáp án, trong đó có trường hợp parser chấp nhận tất cả. | Major R2 | R2 W3 |
| 6 | Phiên bản, đơn vị, tệp riêng và vai trò công cụ chưa đủ rõ khi chỉ đọc thân bài. | Minor | R1 W6–8, R2 W8–9, R3 W5 |

Hai điểm cần đọc đúng phạm vi. §5.5 có ghi EvalScope 1.9.0 cho hai lượt công khai. Điều chưa biết là phân bố các phiên bản ở những lượt khác. B.1 cũng có mô tả cách gộp điểm của từng task. Không nên lặp lại nhận xét rằng bài hoàn toàn thiếu hai thông tin này. Câu trong S2 của R1 về GSM8K cũng cần đọc theo Bảng 8. Khi trích linh hoạt, hai checkpoint vẫn cách nhau 9 câu, mỗi bên đổi 8 lượt chấm mà không đổi tổng. Hòa chỉ xảy ra khi trích nghiêm ngặt sau cả hai can thiệp.

## 6. Câu hỏi cho tác giả

1. Các hiệu ứng có giữ khi model tự sinh đáp án, dùng bộ trích gốc và chạy đủ tập trên nhiều checkpoint mới? Có thể cố định prompt để tách định dạng khỏi cách chấm không? (R1 Q2/Q5, R2 Q4, R3 Q3)
2. Có task ngoài Redux nào cho hai cách hiểu khác nhau của cùng đính chính? Phiên bản nào đã chạy, và tài liệu hoặc maintainer xác nhận ý định đến đâu? (R1 Q1/Q3, R3 Q4)
3. Khi đổi trọng số theo họ, tách fallback và đặt ngưỡng cho chênh lệch nhỏ, bao nhiêu đảo hạng còn đáng diễn giải? Có nguồn độc lập kiểm khóa không? (R1 Q5, R2 Q1–2)
4. Trong các bản có thể dùng cập nhật, bản nào phục vụ đánh giá, bản nào kế thừa, và còn bao nhiêu kết quả khi chỉ giữ liên kết có ID xác minh? Độ nhạy với ngày mốc, ngưỡng ghép và tỷ lệ xóa ra sao? (R1 Q4, R2 Q3/Q5, R3 Q5)
5. Ở cấu hình CLI mặc định, từng ngôn ngữ có bao nhiêu AUTO, REVIEW, SKIP và bao nhiêu lỗi theo kiểm tra độc lập? Matcher trên riêng các câu có cờ hoạt động thế nào? (R3 Q1–2)

## 7. Việc reviewer cho rằng có thể nâng điểm

1. Đo trên thêm model sinh tự do hoặc tìm trường hợp công khai đủ log để chứng minh chênh lệch có hệ quả thực. Ưu tiên trường hợp dùng hai cách chấm trên cùng câu trả lời.
2. Đưa trung bình theo họ, phạm vi quần thể và thay đổi riêng do mở rộng tập đáp án vào thân bài. Tách thống kê mô tả đảo hạng khỏi kết luận về thứ tự năng lực.
3. Thu gọn kiểm kê về nhóm có cơ hội áp dụng sửa đổi, giải thích mẫu số, xác định rõ công cụ hỗ trợ tìm ứng viên. Nếu tiếp tục tuyên bố chất lượng sửa bản dịch, cần đánh giá song ngữ độc lập theo chính cấu hình phát hành.


## 8. Đối chiếu từng cờ

Tổng cộng 25 lượt nêu cờ, gồm 9 của R1, 8 của R2 và 8 của R3. Các dòng gộp giữ nguyên mã gốc. Số trang lấy theo PDF thực. [Kết quả kiểm cờ](flags.json) · [Đối chiếu số chính](coordinator-checks.json) · [Kết quả verifier](verify-study.json)

### 8.1 Xác nhận

Hai lượt nêu cùng một thuật ngữ thiếu định nghĩa. Mình tìm thêm hai lỗi dàn chữ trực tiếp trên bản nộp. Chúng không tính vào 25 cờ.

| Cờ | Trang | Bằng chứng và nguyên nhân | Nguồn |
|---|---:|---|---|
| R1-C8, R3-C2 | 9–10 | “Historical vote IDs” không có định nghĩa trong bài. Bản hiện tại đã bỏ phần mô tả quy trình bỏ phiếu. Sổ cũ còn các cột haiku, codex, sonnet, final cho tùy chọn của công cụ. Nên giải thích trong một câu. Việc loại phiếu đánh giá chưa xác định nguồn gốc đã được giải thích riêng. | <file path="manuscript/sections/11_ethics.tex" /> <file path="release/README.md" lines="141-145" /> <file path="release/study/adjudication_votes.csv" /> |
| Tổng hợp A | 32 | [Lệnh trên PDF](gsm.png) hiện thành `pythonreproduce/gsm8k.py`. Khoảng trắng bị mất trong macro path. Tách chữ python ra ngoài macro. | <file path="manuscript/sections/appendix_e_terms.tex" /> |
| Tổng hợp B | 14 | [Ảnh dòng 1147–1148](space.png) có “5,700answers” và “5,700correct”. Macro số nuốt khoảng trắng phía sau. Thêm cặp ngoặc rỗng sau macro. | <file path="manuscript/sections/appendix_a_copies.tex" lines="37-37" /> |

### 8.2 Hợp lý

19 lượt phản ánh thông tin dễ hiểu nhầm hoặc khó tự kiểm. Không tìm thấy sai số học ở các ca này.

| Cờ | Trang | Kết quả kiểm |
|---|---:|---|
| R1-C9, R2-C1 | 1 | 5.680 lượt đổi trên 69 × 5.679 = 391.851 cặp model–câu. Bảng 4 đủ đơn vị. Tóm tắt nên in rõ mẫu số. <file path="manuscript/sections/00_abstract.tex" /> <file path="manuscript/sections/06_results.tex" /> |
| R2-C2 | 1 | 76 tăng, 18 giảm khi giữ lựa chọn của EvalScope. Với Lighteval là 75 và 15. Nên thay “those choices” bằng tên tập lựa chọn. <file path="release/reproduce/verify_qwen14.py" /> <file path="release/study/qwen14_grades.csv" /> |
| R2-C3 | 1 | Lần audit kiểm hash 57 file dùng tại chỗ sau timeout. Hai lượt công khai không ghi revision. Giới hạn câu về byte trong phạm vi audit. <file path="manuscript/sections/01_introduction.tex" lines="29-29" /> <file path="manuscript/sections/appendix_a_copies.tex" lines="37-37" /> |
| R1-C1 | 6, 28 | Có 6 dòng built on correction, nhưng LumiOpen GoldenSwag có 267 lượt tải, mang dấu b, không đạt điều kiện. Còn 5. Hình 3 đếm 4 bản Redux và 2 adapter, thuộc tập khác. <file path="manuscript/sections/tab_xfam_copies.tex" /> <file path="release/study/census_copies.csv" /> |
| R1-C2, R2-C5, R2-C6 | 6, 9, 25, 33 | Sổ điều khoản có 192 dòng. Bỏ 45 task và 14 nguồn, còn 121 bản sao và 12 file harness. Loại 4 dưới ngưỡng còn 129, bỏ 4 không áp dụng còn 125. Tách 5 Built còn 120 Other mọi thời điểm. Trong 52 mục sau mốc có 5 Built và 47 Other. 127 trong Bảng 12 là quyết định Included ở bước sàng ứng viên, có cả nguồn đính chính. Đây là hai đơn vị đếm. Chưa tái dựng ánh xạ từng ứng viên sang dòng kiểm kê. <file path="release/study/census_terms.csv" /> <file path="release/reproduce/verify_study.py" lines="186-195" /> <file path="manuscript/sections/tab_candidates.tex" /> |
| R1-C3, R3-C3 | 6, 20 | Tính lại từ bảng điểm theo model và nhãn họ được 1,01963 và 0,63987 điểm cho 18 họ. Gộp thành 17 họ cho 0,97643 và 0,62413. B.4 nên ghi cả hai hàng cạnh nhau. <file path="release/study/model_families.csv" /> <file path="release/study/runtime_model_scores.csv" /> |
| R1-C5 | 7, 26–27 | 4 cặp thuộc nhóm không có ID trong toàn khung gồm 2 ở Freedom Arabic, 1 ở Freedom Hindi và 1 ở MBZUAI Arabic. Chỉ bản cuối nằm trong 47 Other sau mốc. <file path="manuscript/sections/tab_allcopies.tex" lines="43-47" /> <file path="manuscript/sections/tab_xfam_copies.tex" /> |
| R1-C6 | 15 | Mã chỉ lấy cạnh có tài liệu và tính được độ khớp khóa. Tính lại trên tệp cạnh cho 30 cạnh, 2.613 cặp cạnh–câu, 99,8852%. Bảng 14 đếm cặp câu–cấu hình. Cần nêu cách lọc, nhất là sau khi bỏ bảng cạnh. <file path="artifact/code/lineage_loss.py" lines="81-95" /> <file path="manuscript/sections/numbers.tex" lines="480-482" /> |
| R1-C7, R2-C7, R3-C1 | 25 | Trong 106 cờ wrong_groundtruth, có 100 thay khóa. Năm câu thiếu đề xuất, một câu đề xuất C trùng khóa gốc. Cả sáu nằm trong 219 câu giữ khóa và lựa chọn của Bảng 1. <file path="release/study/redux_alignment.csv" /> <file path="manuscript/sections/tab_harness.tex" /> |
| R2-C8 | 15 | [Hình 3](fig3.png) thực sự gộp lọc và thay khóa dưới nhãn “fix kept in 2 of 6”. Mỗi nhánh có ghi hành động riêng, nhưng nhãn chung làm mờ phân biệt của RQ1. <file path="artifact/code/plot_lineage_graph.py" lines="46-53" /> |
| R3-C5 | 21 | Có thể suy ra 7 × 373 = 2.611 yêu cầu. Ở ngưỡng 0,65, linter ghi 2.349, khớp tham chiếu 2.335, 4 bị đánh dấu sai và 10 chưa rõ, bỏ qua 262. ID ghi 2.610, khớp 2.596. Đây là so với tham chiếu tự động. Không dùng nhãn consensus để suy precision cho AUTO của CLI. <file path="release/study/triage_summary.csv" /> <file path="release/README.md" lines="105-113" /> |
| R3-C6 | 21 | Lỗi xóa sai ở ngưỡng 0,62 đã được báo trong B.6, hướng dẫn CLI và README. Nên đưa cảnh báo tới ngay lệnh dùng. Phần “không cảnh báo ở đâu khác” chỉ hợp lý nếu nói riêng thân bài. <file path="artifact/code/errata_lint.py" lines="14-17" /> <file path="release/README.md" lines="105-113" /> |
| R3-C8 | 7, 14 | Năm trường hợp GSM8K trong 12 bản có ngày đủ điều kiện. TruthfulQA nằm trong 14 nhưng thiếu ngày tải lên cục bộ. Ghi rõ “Of these 12”. <file path="manuscript/sections/07_census.tex" /> <file path="manuscript/sections/appendix_a_copies.tex" /> |

### 8.3 Loại khỏi danh sách lỗi

| Cờ | Trang | Lý do |
|---|---:|---|
| R1-C4, R3-C7 | 6, 20 | Câu ngay trước đã chuyển sang 100 model bổ sung. Hai model hòa có 32/32 và 37/37 lượt tăng/giảm. Không mâu thuẫn với cả 69 model ban đầu cùng tăng. Có thể nhắc lại “in this second panel”. <file path="manuscript/sections/06_results.tex" /> <file path="manuscript/sections/appendix_b_details.tex" lines="88-88" /> |
| R2-C4 | 1, 5 | Tập gốc 5.700/5.330 cho 2,13304 điểm. Tập khớp 5.690/5.321 cho 2,13934. Chỉ tập đầu bỏ đúng 370 câu như tóm tắt. <file path="release/reproduce/verify_study.py" /> |
| R3-C4 | 24 | Hai đường hiệu chỉnh tiếng Đức khác nhau cùng đạt F1 cao nhất tại 0,75. Harrier đạt 0,93714 và MEXMA đạt 0,94814. Cùng ngưỡng không chứng minh dùng chung quy trình chọn một giá trị cho mọi phương pháp. [Kiểm từ hai tệp dev](flags.json) <file path="analyses/lineage-audit/README.md" lines="14-14" /> |


## 9. So với vòng Sonnet trước

| Cờ đã xác nhận ngày 15/12 | Kiểm lại trên D9FE2A86 |
|---|---|
| R1-C1, R2-C1, R3-C1 về đơn vị ở tóm tắt | Đã đổi “correct answers” thành “responses receiving credit”. Tóm tắt ghi 69 model và 5.679 câu. Mẫu số 391.851 cặp chỉ ghi trực tiếp ở Bảng 4. |
| R1-C3, R2-C8 về Platinum | §3.1 tách ba câu ngoài Redux và giải thích 370/373. Tên mmlu_math vẫn xuất hiện muộn ở B.5 và Bảng 16. |
| R1-C6, R2-C7, R3-C3/C4 về công cụ và thuật ngữ | §7 giới thiệu công cụ tìm ứng viên và trỏ B.6. B.6 có lệnh, cờ và rủi ro. CLEAN đã bỏ khỏi bản chấm. Ngưỡng mặc định và ngưỡng thí nghiệm vẫn khác. |

Hai phiên bản khác nhau cả về phân tích Qwen2.5-14B lẫn phần cắt gọn. Không thể dùng hai lượt để ước lượng riêng tác động của việc rút phụ lục. Các lần sinh của cùng model cũng có thể khác nhau.


## 10. Ưu tiên cho rebuttal và bản sửa

| Phê bình | Bằng chứng có sẵn hoặc việc cần làm |
|---|---|
| “Cả 69 model tăng” có phải do chấp nhận nhiều đáp án? | [Tính lại từ bảng đổi điểm](coordinator-checks.json). Chỉ thay 100 khóa cho 65 tăng, 4 giảm, ròng +2.383. Thêm 30 câu đa đáp án cho +621 và khi đó 69 tăng. Trong 621 có 149 từ 4 câu fallback. Bỏ riêng 149 cho +2.855, tương đương +0,7286 điểm. Không diễn giải thành tăng năng lực. |
| Trung bình có đại diện không? | Nêu rõ 69 model là một tập hữu hạn. Đặt +1,37 và +0,77 cạnh +1,02 và +0,64 khi cân đều 18 họ, cùng +1,03 và +0,65 ở panel bổ sung. Báo 8 đảo hạng trong phân tích chính và 3–5 ở các kiểm tra thay đổi quy ước. Nếu suy rộng, cần nêu quần thể và cách xử lý phụ thuộc trước khi chọn khoảng bất định. |
| Thực tế còn hẹp | §5.4 là điểm tựa tốt để giải thích −166 do đổi đầu vào rồi +58 khi đổi chấm, ròng −108. Nêu rõ giới hạn A–D. Bước nghiên cứu nên ưu tiên là tái hiện trên đầu ra tự sinh của model hiện đại, lưu cả phản hồi, kết quả trích và quyết định chấm. Tách thay đổi do trích đáp án khỏi thay đổi do khóa. |
| Census và công cụ kéo trọng tâm | Dùng sơ đồ đếm ở mục 8.2, sửa nhãn Hình 3, tách cảnh báo CLI. Nếu giữ công cụ với vai trò hỗ trợ audit, tránh hứa hẹn tính đúng nghĩa. Không dùng các phiếu chưa rõ nguồn gốc để xử lý yêu cầu kiểm chứng. |

## Phụ lục · Tệp gốc

| Hồ sơ | Brief | Review gốc | Review theo định dạng |
|---|---|---|---|
| R1 | [Brief 1](brief-r1.txt) | [R1 gốc](review-r1-original.md) | [R1](review-r1.md) |
| R2 | [Brief 2](brief-r2.txt) | [R2 gốc](review-r2-original.md) | [R2](review-r2.md) |
| R3 | [Brief 3](brief-r3.txt) | [R3 gốc](review-r3-original.md) | [R3](review-r3.md) |

[Bản sạch](clean.pdf) · [Chữ theo trang](paper.txt) · [Điểm JSON](results.json) · [Kiểm tra đầu vào](manifest.json) · [Tính số chính](coordinator.py) · [Kiểm cờ](check-flags.py)

Hai script đọc bảng của worktree tại thời điểm chấm. Script kiểm cờ còn dùng tệp cạnh, danh sách ứng viên, hai tệp hiệu chỉnh và bảng Redux trong kho dữ liệu nội bộ ổ D. Các bảng gốc này không được chép sang bộ chấm. Không sửa bản thảo trong vòng này.
