# Chấm thử From Published Corrections to Grading Decisions in NLP Benchmarks theo chuẩn ACL 2027

**15/12/2026 · Overall 3,00/5 (Weak accept) · P(accept) mô phỏng 40,0%.** Cả ba reviewer cho 3. Không có điểm 4 trở lên. Presentation giảm từ 4,00 xuống 3,00; Technical soundness và Evaluation đều giữ 4,00. [Điểm và cờ đã kiểm](results.json)

Bản chấm là PDF 49 trang của worktree `main`, HEAD `3f2449f`, gồm các thay đổi cục bộ của tác giả tại thời điểm chốt. SHA-256 PDF gốc bắt đầu bằng `8d6618a4`. [Bản gốc](submitted.pdf) · [Manifest](manifest.json)

## 1. Cách chấm

- Chạy ba lượt double-blind song song, phiên riêng. Cả ba dùng `gpt-6.3-astra` mức `xhigh`, cùng tiêu chí ACL, cùng hồ sơ và mức hiệu chỉnh 20% trong brief vòng 14/12. Điểm của người tổng hợp nằm ngoài điểm panel. Mức hiệu chỉnh 20% là giả định của buổi chấm thử. Cấu hình nhiệt độ và chi phí USD theo từng lượt không có trong nhật ký. Dùng quota phiên hiện tại.
- Build sạch từ cùng source để kiểm PDF gốc khớp từng byte. Trên bản sao đổi chế độ ACL sang `final` để bỏ số dòng rồi build lại. Thân bài kết thúc ở trang 8, Limitations bắt đầu ở 9, References bắt đầu ở 10. Bản gửi chấm là **7.016 dòng** lấy bằng `pdftotext` từng trang, UTF-8, có đủ 49 mốc trang. Reviewer thấy chữ, bảng và chú thích. Người tổng hợp kiểm thêm bố cục PDF và đối chiếu các cờ với TeX, mã và dữ liệu.
- Mỗi reviewer đã đọc đủ **36 khối**, gồm trang 49. Soát cấu trúc, độ dài trích dẫn và số lượng câu hỏi theo hướng dẫn. Replay public Redux, bộ kiểm PDF, manifest ZIP 78 tệp và verifier offline đều qua. [Nhật ký build gốc](build-review.log) · [Nhật ký build sạch](build-clean.log) · [Kiểm lượt đọc](completion-checks.json) · [Replay công khai](public-source-replay.log) · [Verifier offline](verify-study.json)

**Nhật ký điều chỉnh**

| Điều chỉnh | Lý do và ảnh hưởng |
|---|---|
| Cập nhật đường dẫn, số trang, số dòng và ghi chú bố cục | Đúng snapshot mới. |
| Đọc chỉ phần văn bản của PDF, 200 dòng mỗi khối thay cho đề nghị 400 dòng trong brief vòng trước | Giữ thứ tự đọc hai cột bằng `pdftotext` và tránh đầu ra bị cắt. Các tiêu chí, hồ sơ và câu hỏi chấm giữ nguyên. |
| Dùng ba phiên riêng của model từng dùng ở vòng trước | Giữ đối chiếu cùng model và không chuyển bản thảo sang tài khoản tổ chức khác. |

## 2. Điểm từng giám khảo

| Thang | R1, benchmark và áp dụng thực tế | R2, phương pháp và thống kê | R3, người dùng công cụ đánh giá |
|---|---:|---:|---:|
| Overall merit | 3 | 3 | 3 |
| Expertise | 4 | 4 | 4 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 4 | 4 | 4 |
| Evaluation | 4 | 4 | 4 |
| Presentation | 3 | 3 | 3 |
| Relevance to ACL | 5 | 5 | 5 |
| P(accept) | 0,43 | 0,38 | 0,39 |

## 3. Điểm tổng hợp cuối

| Thang | Lượt này | Lượt 14/12 sau sửa văn phong | Thay đổi |
|---|---:|---:|---:|
| Overall merit | 3,00 | 3,00 | 0 |
| Overall theo trọng số expertise | 3,00 | 3,00 | 0 |
| Expertise | 4,00 | 4,00 | 0 |
| Novelty | 3,00 | 3,00 | 0 |
| Technical soundness | 4,00 | 4,00 | 0 |
| Evaluation | 4,00 | 4,00 | 0 |
| Presentation | 3,00 | 4,00 | −1,00 |
| Relevance to ACL | 5,00 | 5,00 | 0 |
| P(accept) | 40,00% | 41,33% | −1,33 điểm phần trăm |
| Độ lệch Overall (max − min) | 0 | 0 | 0 |
| Số reviewer bảo vệ bài (≥4) | 0 | 0 | 0 |
| Số reviewer phản đối mạnh (=1) | 0 | 0 | 0 |

Theo dải của hướng dẫn, 3,00 là vùng ranh giới. Áp dụng quy tắc không có reviewer bảo vệ bài thì hạ một bậc, sang dải dễ bị loại vòng một trong mô phỏng. Mức giảm 1,33 điểm phần trăm ở P(accept) có giá trị mô tả panel nhỏ dùng cùng một model. Cả hai đại lượng đều thuộc đợt chấm thử. [Điểm vòng trước](../mock-review-2026-12-14-prose/results.json)

## 4. Điểm mạnh chung

| Điểm mạnh | Ai nêu |
|---|---|
| Phân biệt bỏ câu, giữ khóa cũ và chấp nhận khóa mới. Probe A–D và kiểm loader tìm được khác biệt kiểu số 0 so với chuỗi `"0"` mà đọc mã tĩnh dễ bỏ qua. | R1, R2, R3 |
| Giữ nguyên dự đoán, tách tập câu và khóa chấm, loại câu viết lại khỏi so sánh khóa, đối chiếu 5.680 lượt đổi verdict và +3.004 lượt đúng ròng. Kiểm độ nhạy theo môn, họ model, tie và đầu vào. | R1, R2, R3 |
| Tái lập điểm thật cho EvalScope và MMLU-Pro. Trường hợp Gemini minh họa đổi điểm từng câu trong khi tổng công bố làm tròn giống nhau. | R1, R2, R3 |
| Giải thích giới hạn của đồng thuận LLM, phiếu chưa rõ nguồn gốc, lịch sử bổ sung phân tích và phạm vi từng tầng tái lập. Đề xuất lưu scoring digest, ID giữ lại và tập đáp án được chấp nhận. | R1, R2, R3 |
| So với ID baseline mạnh, kiểm stale ID, đảo lựa chọn, phân biệt vá nhầm câu và nhầm lựa chọn. | R3 |

## 5. Điểm yếu chung

| # | Điểm yếu | Mức | Ai nêu |
|---|---|---|---|
| 1 | **Độ bao phủ của bằng chứng vận hành.** Hai điểm EvalScope tái lập được dùng cùng 342 câu và cùng năm khóa đổi, ở phiên bản phần mềm khác commit được audit. HELM đủ 5.700 nhưng so sánh chính sách là chấm lại. Ba bản ghi lm-eval chỉ chứa phần đã lọc và trên 99% phản hồi có ký tự thay thế. MMLU-Pro tái lập được điểm lưu trữ, lệnh gốc chưa biết. Tần suất và tác động trên các lượt công bố khác vẫn mở. | MAJOR ở R1/R3, MINOR ở R2 | R1-W2, R2-W3, R3-W1 |
| 2 | **Phạm vi census và ý nghĩa của omission.** Cơ hội tải bản cập nhật xác định được ở 12 mục, gồm 7 hậu bản và 5 bản GSM8K. Trong nhóm Other, bảng mới tách quan sát rõ hơn. Nhiều bảng phụ vẫn xoay quanh carrying credit cũ, gồm suy từ 373 cờ sang 100 khóa ở Lite. | MAJOR ở R1 về cơ hội, R2 về thống kê, MINOR ở R3 | R1-W1/W3/W5, R2-W2/W7, R3-W5/W6 |
| 3 | **Lọc câu đồng thời đổi trọng số môn.** Hiệu ứng micro gộp chênh trong từng môn và thay tỷ lệ số câu mỗi môn. Bỏ từng môn là một phép kiểm khác. Phép kiểm bổ sung của người tổng hợp cho thấy đổi trọng số chỉ làm giảm mức tăng khoảng 0,065 điểm ở panel 69 và 0,071 điểm ở panel 100. So sánh đầy đủ với phép tổng hợp native từng framework vẫn thiếu. | MAJOR ở R2, MINOR ở R3 | R2-W1, R3-W4 |
| 4 | **Độ đúng của patch đa ngôn ngữ.** Tham chiếu chia sẻ ID/vị trí với baseline và suy thứ tự lựa chọn từ mẫu đồng thuận theo môn. Ba ca Yoruba cho thấy lỗi tham chiếu, ví dụ Italy cho thấy nguy cơ đổi nghĩa. Dải 99,40–99,86% chỉ biến thiên phán quyết còn mở. | MAJOR ở R3, MINOR ở R2 | R2-W4, R3-W2 |
| 5 | **Chính sách dùng linter chưa khớp đánh giá.** Ngưỡng CLI 0,62, ngưỡng frozen 0,65 và ngưỡng German 0,45 thuộc các thiết lập khác nhau. Ngưỡng mặc định có một ca xóa nhầm câu. `--fix` có thể đưa REVIEW vào file ứng viên. Ưu thế của ID trên bảy bản tự nhiên đo theo tham chiếu hiện có. | MAJOR ở R3, MINOR ở R1/R2 | R1-W4, R2-W6, R3-W3 |
| 6 | **Câu chuyện bị dàn rộng.** CLEAN, placebo, carrying credit, patch và provenance cùng xuất hiện dưới nhiều tập câu và chính sách. Chi tiết tái lập phần phụ cũng rải rác. Độ mới được đánh giá chủ yếu ở việc nối annotation tới hành vi chấm và các verdict đã lưu. | MINOR | R1-W5, R2-W5/W6/W7, R3-W6/W7 |

Phép kiểm đổi trọng số ở mục 3 dùng số đếm theo môn trong hai ledger và 57 môn ban đầu có cùng 100 câu. Giữ trọng số gốc ở bước đo thay đổi trong môn, rồi tính phần đổi trọng số tại độ chính xác sau lọc. Mức tăng trong môn là **+1,4365** và **+1,1027** điểm phần trăm, so với micro **+1,3716** và **+1,0313**. Đây là kiểm tra sau khi chấm, trên hai panel cố định. [Kết quả phân rã](subject-weight-diagnostic.json)

## 6. Câu hỏi cho tác giả đã gộp

1. Có lượt Redux replacement-aware đầy đủ gồm input đã ghim, task/version, dự đoán và điểm công bố để tái lập không? Hai phiên bản EvalScope khác nhau bao nhiêu trên toàn bộ 5.700 câu về khóa, đa đáp án và câu viết lại?
2. Khi giữ trọng số môn bằng nhau, hai hiệu ứng filtering và answer acceptance còn bao nhiêu? Mỗi task và mỗi lượt công bố tổng hợp điểm theo quy tắc nào?
3. Năm bản GSM8K có file xác định ra sau release thể hiện những hành động nào, trên bao nhiêu relabel và exclusion đánh giá được? Những phần nào của census dựng lại được từ các revision công khai?
4. Có thể kiểm mù độc lập, lấy mẫu theo tầng trên patch đa ngôn ngữ, gồm các edit cả hai phương pháp chấp nhận, các abstention và các ca đảo phương án không?
5. Với CLI đúng phiên bản phát hành, cấu hình nào tạo file ứng viên chỉ từ quy tắc đã đánh giá? Coverage, lỗi và hoãn duyệt theo từng ngôn ngữ so với ID-first ra sao?
6. Bảng nào về patch được dựng từ nguồn công khai, bảng nào kiểm từ ledger lưu sẵn? Cách sinh relabel và deletion, phân bố placebo và khoảng bất định của CLEAN được định nghĩa ở đâu?

## 7. Việc giúp tăng điểm đã gộp

1. **Bổ sung một lượt công bố đầy đủ.** Mục tiêu là nối được phiên bản dữ liệu, config, runtime, grade từng câu và score trên cùng lượt. Nếu chưa tìm được, đối chiếu hai commit/phiên bản EvalScope trên 5.700 câu để xác định phần bằng chứng có thể mở rộng từ 342 câu. Thu hẹp câu về tác động đã quan sát đúng phạm vi đó.
2. **Tập trung story vào quyết định chấm.** Thêm phép phân rã theo môn vào kết quả chính. Dùng bảng kết quả quan sát để nói về census, nêu rõ **5 bản sửa lỗi GSM8K và 7 hậu bản** trong 12 trường hợp. Chuyển thước đo cũ thành đối chiếu lịch sử ngắn. Tạo bảng chỉ dẫn ngắn nối câu hỏi nghiên cứu với mẫu số, chính sách và lệnh tái lập.
3. **Chọn đúng vai trò cho linter.** Với phạm vi công cụ chẩn đoán, nêu ID-first có kiểm tra và đầu ra cần người duyệt ngay nơi giới thiệu. Nếu giữ đánh giá patch như một đóng góp chính, dùng kiểm tra nghĩa song ngữ độc lập và kiểm đúng chế độ CLI, trình bày coverage và lỗi cùng mẫu số.

## 8. Lỗi kiểm được

### 8.1 Xác nhận

| # | Trang | Lỗi | Ai nêu | File |
|---|---:|---|---|---|
| F1 | 20, 39–40 | Dẫn Table 16 như thống kê từng bản sao. Table 16 gộp theo loại, Table 15 mới liệt kê từng bản. | R1-C1 | <file path="manuscript/sections/appendix_a_copies.tex" lines="199-199" /> <file path="manuscript/sections/tab_families.tex" /> <file path="manuscript/sections/tab_allcopies.tex" /> |
| F2 | 28, 32 | Câu tổng kết compute bỏ sót phép tính vector tiếng Anh bằng BGE-M3 trên RTX 3050. | R1-C2, R3-C2 | <file path="manuscript/sections/appendix_b_details.tex" lines="256-256" /> <file path="manuscript/sections/appendix_b_details.tex" lines="381-381" /> |
| F3 | 20, 38 | Table 13 gộp cạnh lineage theo loại. Phần dẫn mô tả như có kết quả cho từng cạnh. | R3-C1 | <file path="manuscript/sections/appendix_a_copies.tex" lines="197-197" /> <file path="manuscript/sections/tab_edges.tex" /> |
| F5 | 44 | Ba số `reweighted (max)` thiếu công thức trong bài. Mã lấy tỷ trọng size từng môn của full MMLU rồi nhân chênh lệch đo trong các mục Redux của môn đó, tính trên từng model và lấy max. | R2-C2 | <file path="manuscript/sections/tab_upheld.tex" lines="10-10" /> <file path="artifact/code/upheld.py" lines="63-67" /> |
| F6 | 9, 32 | “about 3% of all predictions” quá rộng. Kiểm phần cứng chỉ báo 172/5.703 dự đoán của Qwen2.5-0.5B-Instruct. | R2-C3 | <file path="manuscript/sections/10_limitations.tex" lines="12-12" /> <file path="manuscript/sections/appendix_b_details.tex" lines="381-381" /> |

### 8.2 Hợp lý

| Mục | Nhận xét |
|---|---|
| F4, R2-C1 | Table 29 và 30 cùng hiện SW, seed 0, ngưỡng 0,65 nhưng cascade/no-anchor lần lượt hiện 92,1/95,8 và 92,2/95,9. Hai bảng lấy từ các lượt chạy khác nhau; dữ liệu gốc có cùng số dương 4.539, số âm 1.161 và số link dự đoán, nhưng số true positive khác (3.980/4.370 so với 3.984/4.372). Đã xác nhận chênh lệch giữa các lượt, chưa xác định nguyên nhân hay giá trị nào cần thay. Bài cần nói rõ điều kiện từng bảng. <file path="artifact/results/lineage_eval.csv" /> <file path="artifact/results/lineage_tau_curves.csv" /> <file path="manuscript/sections/tab_lineage_extra.tex" /> |
| R2-W1, R3-W4 | Micro là phép đo có định nghĩa. Thiếu phân rã để đọc nguyên nhân. Phép kiểm cố định trọng số cho thấy hiệu ứng lọc giữ chiều và cỡ tương tự. [Kết quả phân rã](subject-weight-diagnostic.json) |
| R2-W2, R1-W3, R3-W5 | Trọng số removal cũ không định danh chủ ý. Lite có kỳ vọng 2,645 câu và xác suất không giữ câu nào là 0,03966 theo mô hình lấy đều trong các nhóm. Kiểm Fisher hai phía chỉ dùng 100 khóa có p thô 0,0523. Hai kiểm định hỏi các câu khác nhau. <file path="release/study/lite_cells.csv" /> <file path="release/reproduce/verify_outcomes.py" /> |
| R1-W2, R2-W3, R3-W1 | Phạm vi thực tế còn hẹp là nhận xét có căn cứ. Replay xác nhận hai điểm EvalScope, mỗi điểm thay 5/342 khi trả về khóa cũ. Hai lượt chia sẻ tập câu, các khóa và phiên bản. [Replay](public-source-replay.log) |
| R1-W1/W5, R2-W4–W7, R3-W2/W3/W6/W7 | Đây là giới hạn về diễn giải, đặt ưu tiên, quy trình sử dụng và khả năng dựng lại kết quả phụ. Không có phép kiểm đơn lẻ có thể xác nhận các đề nghị như một lỗi số học. |

### 8.3 Loại

Không có cờ trong bảng `Checkable issues` bị loại. Bảy lượt nêu gộp thành sáu cờ. Năm cờ được xác nhận và một cờ xếp Hợp lý.

## 9. So với lượt trước

| Vấn đề hoặc lỗi vòng trước | Trạng thái lượt này |
|---|---|
| Chưa có điểm Redux công bố nối trực tiếp với runtime | Tiến bộ rõ. Tái lập 298/342 và 294/342 từ hai lượt EvalScope 1.9.0. Trả năm khóa cũ về 293/342 và 289/342, tức mỗi lượt giảm 1,46 điểm phần trăm. Coverage vẫn tập trung vào cùng một mẫu nhỏ. HELM bổ sung bằng chứng trên toàn bộ câu theo thiết kế chấm lại. [Replay](public-source-replay.log) |
| Định nghĩa population và gộp edit với omission | §6 và Table 7 phân biệt các kết quả, nói rõ row task có thể gộp named config, và ghi các bản dịch loại vì linkage. Trong 47 Other có hai bản thấy key match, một qua embedding và một mang ba khóa từ parent. Hai trường hợp chưa chứng minh dùng Redux. Thước đo cũ và phạm vi cơ hội còn kéo điểm ở phụ lục. <file path="manuscript/sections/07_census.tex" /> <file path="release/study/post_outcomes.csv" /> |
| Dẫn bảng gộp lineage edges và bảng loại bản sao như từng quan sát | Còn cả hai, nay là Table 13 và 16. Xem F1/F3. |
| Mô tả thiết bị CPU quá rộng | Còn. Xem F2. |
| “matched false-link rates” ở thí nghiệm anchor | Còn. Bảng dùng trần 5%, tỷ lệ đạt thực tế không trùng giữa các biến thể. <file path="manuscript/sections/appendix_c_lineage.tex" lines="17-21" /> <file path="manuscript/sections/tab_lineage_extra.tex" /> |
| Miêu tả 33 bản trong lineage frame là “linked by the full cascade” | Còn. Tập này có cả ID, vị trí và đường transitive. <file path="manuscript/sections/tab_candidates.tex" lines="17-17" /> <file path="manuscript/sections/appendix_a_copies.tex" lines="183-184" /> |
| Kiểm precision độc lập và linter có cấu hình dễ tái lập | Còn. Các reviewer ghi nhận disclosure, các baseline/synthetic stress tests và việc loại phiếu chưa rõ provenance. |
| Các điểm cần giải thích mới | Phân rã weighting theo môn, cách tính `reweighted (max)`, phạm vi câu về độ nhạy phần cứng và điều kiện hai bảng F1. |

## 10. Gợi ý cho rebuttal hoặc bản sửa

| Phê bình | Bằng chứng có sẵn hoặc việc cần làm |
|---|---|
| “Chỉ là các cấu hình có thể xảy ra” | Dẫn hai điểm EvalScope công bố, số câu, phiên bản, mức −1,46 điểm khi hoàn khóa cũ. Đọc MMLU-Pro là bằng chứng riêng về hiệu ứng revision. Nêu giới hạn của mẫu EvalScope, log lm-eval và phép chấm lại HELM. |
| “Tăng do thay tỷ trọng môn” | Đưa phép kiểm giữ trọng số gốc (+1,44 thay vì +1,37; panel kiểm tra +1,10 thay vì +1,03). Sau đó xác định và replay phép tổng hợp native nếu muốn đối chiếu điểm theo từng task. |
| “Không rõ census đếm cái gì” | Dùng Table 7 ngay khi kết luận, ưu tiên các bản có cơ hội rõ ràng, nêu trường hợp chỉ biết vắng mặt và điều kiện linkage. Đặt 93,03% Lite bên cạnh giả định lịch sử hoặc cắt nếu không phục vụ câu hỏi chính. |
| “Tool thiếu chính sách triển khai” | Nêu thứ tự ID đã kiểm → đối chiếu nội dung và option → duyệt. Viết rõ `--fix` và REVIEW làm gì, ghi ngưỡng/chính sách và tác động. Lấy mẫu độc lập trước khi diễn giải tỷ lệ agreement thành precision. |
| “Bài khó theo dõi” | Sửa các cờ câu chữ và bảng ở mục 8, gộp hướng dẫn tái lập, dành không gian thân bài cho native behavior, verdict trên fixed predictions và public replay. Giữ thân bài tám trang. |

## Phụ lục. Tệp gốc

- Review nguyên văn [R1](review-r1.md), [R2](review-r2.md), [R3](review-r3.md).
- [Hướng dẫn của tác giả](review-guidelines.md), [brief chung](brief-common.txt), brief [R1](brief-r1.txt), [R2](brief-r2.txt), [R3](brief-r3.txt).
- [PDF đã chốt](submitted.pdf), [PDF sạch](clean.pdf), [chữ trích 49 trang](paper.txt).
- [Điểm và phân loại lỗi](results.json), [kiểm hoàn thành](completion-checks.json), [manifest snapshot](manifest.json), [đối chiếu snapshot và ZIP](verification.json).
- [Public replay](public-source-replay.log), [đếm offline](public-counts-checked.json), [verify study](verify-study.json), [phân rã trọng số môn](subject-weight-diagnostic.json).
