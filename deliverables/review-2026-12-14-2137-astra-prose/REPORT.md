# Chấm thử ERRATA theo rubric ACL 2027 · 14/12/2026

**Overall 3,00/5 (Weak accept), cả ba giám khảo cùng cho 3. Không có giám khảo nào cho từ 4 trở lên. P(accept) mô phỏng trung bình 0,413.**

Bản chấm trên nhánh `plan-to-4` tại HEAD `6be9f94946cbd49cc62ac5436c9e609bd2bb6179` cùng phần sửa cục bộ, PDF 47 trang. SHA-256 bản chấm là `2a74f35d38c9a63f8a0cc6e68e1485a169c76d4910f9feb9526500e794e393b5`. Kết luận ở trang 8, Limitations và Ethics bắt đầu trang 9, References trang 10, phụ lục A–E đến trang 47. [Manifest](manifest.json)

Cả ba tăng Evaluation từ 3 lên 4. Họ ghi nhận kiểm thử A–D, kiểm độ nhạy trên panel bổ sung và khả năng tái lập đường chấm Redux. Novelty giữ ở 3. Hai điểm ghìm mức Overall là ý nghĩa thực tế của các khác biệt chấm điểm và cách census quy nhiều loại thay đổi về cùng một chỉ số.

## 1. Cách chấm

- Theo [hướng dẫn tác giả](review-guidelines.md), dùng ba reviewer độc lập chạy song song. Giữ model `gpt-6.3-astra`, effort `xhigh`, ba hồ sơ, rubric 1–5 và mốc hiệu chỉnh 20% của vòng trước. Giả định 20% phục vụ hiệu chỉnh prompt. Điểm gộp chỉ gồm ba reviewer mù. Mô phỏng dùng thang 1–5 của hướng dẫn, trong khi quy trình chính thức của ACL dùng ARR. [ACL 2027 Call for Papers](https://2027.aclweb.org/calls/main/)
- Bản build ở chế độ review khớp từng byte với PDF hiện tại. Bản chấm chữ dựng lại từ cùng nguồn với tùy chọn ACL `final` để bỏ số dòng. Kiểm tra trực quan trang 1, 5, 8 và 9. Dùng `pdftotext` UTF-8 riêng từng trang thay cho markitdown vì bài có hai cột. Giám khảo chỉ thấy văn bản và caption.
- Ba reviewer dùng các phiên riêng trên quota hiện tại. Mỗi phiên đọc file chấm theo khối 400 dòng. Nhật ký hiển thị tối đa 16.000 ký tự ở năm khối, nên mỗi reviewer đọc lại các khối đó theo từng 200 dòng rồi nộp lại bài review đầy đủ. Đã kiểm độ phủ tới cuối trang 47, đúng định dạng và điểm trước sau lượt đọc bổ sung trùng nhau. Không gửi review khác hay bối cảnh chỉnh sửa cho reviewer. [Kiểm độ phủ](completion-checks.json)
- Hai vòng giữ phần nội dung chung của brief và hồ sơ. Khác biệt gồm metadata của PDF mới, cách đếm dòng LF và việc đọc lại các đoạn bị cắt. Temperature để mặc định dịch vụ. Hệ thống không cung cấp chi phí USD cho các phiên này. Dùng quota hiện tại theo phương án phiên độc lập trong mục 11 của hướng dẫn. Đã đối chiếu 68 hash nguồn, 68 tệp ZIP và các cờ theo nguồn liên quan. [Đối chiếu dữ liệu](verification.json)

## 2. Điểm từng giám khảo

| Thang | R1 · Benchmark | R2 · Thống kê | R3 · Hạ tầng |
|---|---:|---:|---:|
| Overall merit | 3 | 3 | 3 |
| Expertise | 4 | 4 | 4 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 4 | 4 | 4 |
| Evaluation | 4 | 4 | 4 |
| Presentation | 4 | 4 | 4 |
| Relevance | 5 | 5 | 5 |
| P(accept) | 0,43 | 0,43 | 0,38 |

## 3. Điểm tổng hợp cuối

| Thang | Lượt này | Lượt trước | Thay đổi |
|---|---:|---:|---:|
| Overall merit | 3,00 | 3,00 | 0,00 |
| Expertise | 4,00 | 4,00 | 0,00 |
| Novelty | 3,00 | 3,00 | 0,00 |
| Technical soundness | 4,00 | 3,67 | +0,33 |
| Evaluation | 4,00 | 3,00 | +1,00 |
| Presentation | 4,00 | 4,00 | 0,00 |
| Relevance | 5,00 | 5,00 | 0,00 |
| P(accept) | 0,413 | 0,420 | −0,007 |
| Overall theo trọng số expertise | 3,00 | 3,00 | 0,00 |
| Độ lệch Overall | 0 | 0 | 0 |
| Số reviewer bảo vệ bài (≥4) | 0/3 | 0/3 | 0 |
| Số reviewer phản đối mạnh (=1) | 0/3 | 0/3 | 0 |

Theo mục 9.3, điểm 3,00 ở vùng ranh giới. Điều kiện không có reviewer nào bảo vệ bài hạ kết luận heuristic xuống một bậc. Lượt trước là bản 45 trang cùng cấu hình chấm, SHA-256 bắt đầu `36d01833`. Các reviewer mới cho biết phần đánh giá đã tiến bộ. Chênh lệch điểm chỉ mô tả hai lượt chấm AI, với độ bất định do các lần lấy mẫu reviewer. P(accept) là ý kiến mô phỏng của ba reviewer.

## 4. Điểm mạnh chung

| Điểm mạnh | Ai nêu |
|---|---|
| Kiểm thử native đủ A–D và đối chiếu bộ lọc upstream. Trường hợp số 0 và chuỗi "0" cho thấy vì sao cần kiểm cả loader lẫn grader. | R1, R2, R3 |
| Giữ cố định dự đoán, đo riêng việc lọc câu và đổi đáp án được chấp nhận. 5.680 quyết định đổi, với chênh lệch ròng 3.004 lượt được tính đúng. | R1, R2, R3 |
| Kiểm độ nhạy theo môn, nhóm model, cách phá hòa, câu lệch và cách xử lý chú thích. Nhóm 100 model bổ sung cho kết quả cùng chiều ở mức trung bình. | R1, R2, R3 |
| MMLU-Pro có cả phép kiểm đổi revision có kiểm soát và hồ sơ dự đoán công khai. Phép đối chiếu ở từng câu tách biệt với điểm tổng do bên thứ ba công bố. | R1, R2, R3 |
| Hướng dẫn ghi revision, item filter, tập đáp án và mã băm. Bộ tái lập phần Redux cho phép kiểm từ dữ liệu công khai tới kết quả chấm. | R1, R2, R3 |

## 5. Điểm yếu chung

| # | Điểm yếu | Mức và người nêu |
|---|---|---|
| 1 | Chưa gắn được ba đường chấm Redux với điểm số của một lượt đánh giá công khai. Case MMLU-Pro liên quan cùng họ, chỉ 14 câu đổi khóa và chỉ một hồ sơ dùng khóa mới. Hai nhóm model dùng cùng câu hỏi và dữ liệu dự đoán lịch sử. | R3 MAJOR, R1 và R2 MINOR |
| 2 | Chỉ số census gộp sửa khóa trực tiếp, loại câu kế thừa và loại câu suy ra bằng thống kê. Với MMLU, phép kiểm có thể dùng 373 cờ còn tỷ lệ chính dùng 100 câu đổi khóa. Global-MMLU-Lite là ca quyết định kết quả 1/47. | R1 và R2 MAJOR, R3 MINOR |
| 3 | Đơn vị của 45 task cần làm rõ. Bảng 15 gộp một số cấu hình thành một dòng, trong khi mục 3.1 định nghĩa task là cấu hình có tên. Các bản không nối được còn bị loại trước khi tính census. | R1 MAJOR, R2 MINOR |
| 4 | Linter đa ngôn ngữ dùng tham chiếu có chung ID hoặc vị trí với baseline. Khoảng precision được báo cáo phụ thuộc các nhãn đã gán. Ngưỡng 0,62 và hành vi ghi REVIEW của CLI làm cho số ở cấu hình đóng băng 0,65 khó áp dụng trực tiếp. | R3 MAJOR về tham chiếu, R1 và R2 MINOR về công cụ |
| 5 | Gói công khai hỗ trợ dựng lại các phép chấm tiếng Anh. Bằng chứng về các bản sao đã ẩn danh, một số vector và các phép nối đa ngôn ngữ vẫn có giới hạn kiểm tra độc lập. | R1, R3 MINOR |

## 6. Câu hỏi cho tác giả

1. Có lượt đánh giá công khai nào đủ provenance để xác định revision, bộ lọc và tập đáp án của đúng một cấu hình Redux đã kiểm, rồi dựng lại điểm đã công bố?
2. Nếu dùng cùng 100 câu đổi khóa cho phép kiểm loại bỏ, trọng số và mẫu số chính của MMLU, Global-MMLU-Lite và các ca khác sẽ được phân loại ra sao sau hiệu chỉnh đa kiểm định?
3. 34 task mặc định và 11 task sửa lỗi được đếm theo quy tắc nào khi cấu hình chia sẻ file hoặc là alias? Các bản không nối được ảnh hưởng thế nào đến tập bản sao được phân tích?
4. Có thể chạy lại cấu hình linter và bộ lọc đã đánh giá bằng một lệnh rõ ràng hay không? Mức bao phủ và lỗi còn lại ra sao nếu kiểm ngẫu nhiên cả các ca hai phương pháp cùng chấp nhận?
5. Các lần lấy mẫu placebo cho CLEAN mô phỏng thay khóa và loại câu thế nào? Khoảng của số cặp đảo hạng dư được sinh từ phân phối nào?

## 7. Việc giúp tăng điểm

- **Chứng minh một lần sử dụng thực tế.** Tìm một lượt Redux công khai có revision, bộ lọc và đích chấm truy được đến điểm đã báo cáo. Một case bản sửa đi vào grader ở benchmark ngoài họ MMLU cũng trả lời được câu hỏi về phạm vi.
- **Đưa số đếm tách theo hành động vào census.** Báo sửa trực tiếp, loại rõ ràng, vắng mặt kế thừa, loại suy ra và chưa nối được. Làm rõ đơn vị task và đối chiếu phép kiểm chỉ trên các câu thuộc cùng mẫu số.
- **Ghi rõ giới hạn của linter trong tài liệu sử dụng.** Nêu cấu hình đã thẩm định, ca ghi REVIEW và ca xóa nhầm. Nếu muốn đưa ra claim về an toàn khi vá, cần kiểm ngữ nghĩa độc lập cả các sửa đã được chấp nhận.

## 8. Lỗi kiểm được

### 8.1 Xác nhận

Các bản review có tám lượt nêu cờ, quy về năm lỗi riêng. Bốn cờ gồm ba mô tả bảng và một mô tả môi trường chạy. Cờ còn lại nói quá phạm vi của phép so false-link. Các lỗi nằm ở phụ lục.

| # | Trang | Lỗi và nguyên nhân đã kiểm | Ai nêu | File nguồn |
|---|---:|---|---|---|
| F1 | 19, 36 | Văn bản và caption gọi Table 11 là kết quả theo từng cạnh. Bảng chỉ có năm dòng nhóm quan hệ. Mỗi dòng cộng nhiều cạnh. | R1-C1 | `manuscript/sections/appendix_a_copies.tex:174–176`, `manuscript/sections/tab_edges.tex` |
| F2 | 19, 37–38 | Table 14 được mô tả là số đếm từng bản sao. Bảng phân theo loại bản sao. Table 13 mới có từng bản. | R1-C2, R2-C3 | `manuscript/sections/appendix_a_copies.tex:178`, `manuscript/sections/tab_families.tex`, `manuscript/sections/tab_allcopies.tex` |
| F3 | 26, 30 | “Everything else ran on CPU” có phạm vi quá rộng. Phần trước ghi việc tính vector tiếng Anh dùng RTX 3050 Laptop, bên cạnh các GPU đã nêu trong đoạn compute. | R1-C3, R2-C1, R3-C2 | `manuscript/sections/appendix_b_details.tex:235,360` |
| F4 | 33, 44 | Đoạn mô tả nói tỷ lệ nối sai đã được ghép bằng nhau. Phép so dùng chung mức trần 5%. Dữ liệu sweep ở Global-MMLU sw cho 4,05% với full và 1,38% khi bỏ anchor, với recall lần lượt 74,4% và 77,3%. Kết quả recall tại mức trần vẫn đúng. | R2-C2 | `manuscript/sections/appendix_c_lineage.tex:18–21`, `manuscript/sections/tab_lineage_extra.tex`, `artifact/results/lineage_tau_curves.csv` |
| F5 | 36–37 | Hàng 33 ứng viên ghi “linked by the full cascade”. Mã gán nhãn theo việc thuộc lineage frame. Nhóm chứa cả bản dùng ID có tài liệu hoặc vị trí đã đối chiếu. Số 33 là số ứng viên của nhóm. | R3-C1 | `manuscript/sections/tab_candidates.tex:17`, `artifact/code/xfam_candidates.py:138–156`, `manuscript/sections/tab_allcopies.tex` |

### 8.2 Hợp lý

| Mục | Nhận xét đã đối chiếu |
|---|---|
| Mẫu số census, R1-W1 và R2-W6 | `artifact/code/xfam_census.py:355,361` và Table 15 thực sự gộp TruthfulQA MC1/MC2 và hai tên BBH thành hai dòng tương ứng. Bảng 10 có phạm vi dữ liệu MMLU rộng hơn 45 task của census. Các con số kiểm được theo ledger. Người đọc cần một quy tắc đếm rõ hơn để giải thích phạm vi. |
| Global-MMLU-Lite, R1-W2/R2-W1/R3-W4 | Đối chiếu Bảng 16 và `analyses/harmonised-removal/results-parent-aware/removal_tests.csv`. Phép kiểm 373 cờ dùng 372 loại, 1 giữ, với 5.132 loại và 198 giữ trong nhóm không gắn cờ. Nếu chỉ lấy 100 câu đề xuất thay khóa, Fisher một phía cho $p=0{,}02353$ trước hiệu chỉnh. Kết quả của phép kiểm hẹp hỗ trợ yêu cầu phân tích cùng mẫu số. |
| MMLU-STEM, R2-W2 | Kiểm bảng removal xác nhận 0 tầng môn có thông tin, trong khi phép kiểm gộp có ý nghĩa. Phù hợp với việc chọn nguyên môn. Tín hiệu này tự nó chưa xác lập chọn câu vì bản sửa. |
| Nguồn sử dụng thực tế, R1-W3/R2-W3/R3-W1 | §6.3 và Limitations giới hạn đúng phạm vi. Hồ sơ MMLU-Pro cho biết khóa lưu trong output. Phép chạy hai grader có kiểm soát là nguồn bằng chứng khác. |
| Tham chiếu, vận hành và khả năng tái lập linter, R1-W4/R2-W4/R3-W2–W6 | Phụ lục B ghi sự khác biệt 0,62/0,65 và thiếu kiểm nghĩa độc lập. `release/REDUX.md`, `release/NATIVE.md` và `release/SCORES.md` hỗ trợ tái lập phần chính. Appendix E nói rõ những snapshot và danh tính nào được giữ riêng. |
| Placebo CLEAN, R2-W5 | Appendix B.2 nêu nhóm theo độ khó và đối tượng so, nhưng không mô tả đủ trong bài cách sinh khóa thay thế, mặt nạ loại câu và khoảng của số đảo hạng dư. Đây là thiếu chi tiết ở phân tích phụ. |

### 8.3 Loại

Không có cờ cụ thể nào trong ba bảng bị loại hoàn toàn. Các cờ xác nhận ở trên liên quan cách mô tả bảng, phép kiểm hoặc môi trường chạy. Một số yêu cầu bổ sung bằng chứng thuộc 8.2.

## 9. So với lượt trước

| Điểm của vòng trước | Trạng thái |
|---|---|
| Spanish Redux được tính điểm cho ba câu vốn vắng ở bản cha | Đã sửa. Ba câu được ghi là vắng mặt kế thừa, không có câu bị loại trong 370 cờ thuộc tập cha. |
| fxmarty bị coi là loại 28 câu không gắn cờ | Đã sửa. Khôi phục 28 liên kết, giữ đủ 5.330 câu đối chứng và kiểm cả thứ tự lựa chọn. |
| Chỉ thử chọn A | Đã mở rộng A–D. Kiểm lại 66.920 phán quyết lưu, không có mask khác kỳ vọng. |
| Bộ công khai chỉ kiểm bảng tổng hợp | Đã thêm 5.700 liên kết, danh tính 10 đầu vào lệch và hướng dẫn xây dựng trace, grader và điểm từ nguồn đã ghim. Bằng chứng có thể tái lập về census đa ngôn ngữ vẫn hạn chế. |
| Chọn 69 model chưa rõ | Có quy tắc kiểm đủ run, loại 7 trong 76 ứng viên, kiểm độ nhạy theo môn và thêm nhóm riêng 100 model. Danh sách 76 ban đầu vẫn là mẫu thuận tiện. |
| Bằng chứng tập trung ở Redux | Đã bổ sung MMLU-Pro với kiểm soát revision. Cả ba vẫn hỏi quy mô tác động lên điểm được báo cáo hoặc một ca ngoài họ MMLU. |
| “Table 2 in §3” | Đã chỉ tới §5.1. Sáu repository và bảy mục ứng viên cũng đã được giải thích bằng trường hợp MultiPL-E. |

## 10. Gợi ý cho rebuttal hoặc bản sửa

| Phê bình | Bằng chứng hiện có hoặc việc cần làm |
|---|---|
| Tác động thực tế | Dẫn phép thử MMLU-Pro ở §6.3 với 14 câu và 138 lựa chọn, nêu nguồn và phạm vi. Để trả lời yêu cầu mạnh hơn cần truy vết một lượt đánh giá công khai đến điểm báo cáo. |
| Chỉ số census | Đưa 3/52 theo nội dung snapshot và 2/52 theo tập câu của bản cha đi kèm breakdown, rồi báo Lite riêng. Câu trả lời đầy đủ cần chạy lại phép kiểm đúng mẫu số và thống kê số task khi tách nhóm cấu hình. |
| Độ tin cậy của grader | Nêu 66.920 kết quả A–D và 5.680 thay đổi trên dự đoán cố định. Mở rộng sang parser free-form là một phép kiểm khác. |
| Công cụ vá | Giữ claim ở mức hỗ trợ chẩn đoán. Chỉ rõ ngưỡng, quyết định ghi file, đối chiếu mặc định và kiểm tra ngữ nghĩa nếu muốn tuyên bố mạnh hơn. |
| Gói tái lập | Bản hiện hành có 68 tệp khớp manifest. Audit kỹ thuật trước đã tái hiện một test lỗi kiểu cột với pandas 3.1.2. Cần sửa test đó trước khi gửi gói cho reviewer chạy. |
| Các lỗi mô tả | Sửa năm cờ ở mục 8.1, sau đó kiểm lại số trang và tham chiếu. |

## Phụ lục. Tệp gốc

- [Review R1](review-r1.md), [Review R2](review-r2.md), [Review R3](review-r3.md).
- [Brief chung](brief-common.txt), [brief R1](brief-r1.txt), [brief R2](brief-r2.txt), [brief R3](brief-r3.txt), [hướng dẫn](review-guidelines.md).
- [PDF gốc](submitted.pdf), [PDF đã bỏ số dòng](clean.pdf), [chữ trích theo từng trang](paper.txt).
- [Manifest](manifest.json), [điểm và cờ](results.json), [kiểm chứng dữ liệu](verification.json), [kiểm độ phủ lượt đọc](completion-checks.json).
- [Log build gốc](build-review.log), [log build bỏ số dòng](build-clean.log).
