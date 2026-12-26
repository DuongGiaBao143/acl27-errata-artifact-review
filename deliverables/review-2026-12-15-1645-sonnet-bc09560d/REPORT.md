# Chấm thử ERRATA theo rubric ACL 2027 · 15/12/2026

**Overall 2,67/5 — R1 2, R2 3, R3 3.** Không reviewer nào cho 4. Cả ba cho Presentation 2/5. P(accept) mô phỏng trung bình 30%. [Điểm và metadata](results.json)

Bản chấm là PDF **46 trang**, SHA-256 **BC09560D…**, worktree `main` ở HEAD `3f2449f` với thay đổi cục bộ của tác giả. [PDF gốc](submitted.pdf) · [Manifest](manifest.json)

## 1. Cách chấm

- Dùng **Claude Sonnet 5.5**, alias **`--model sonnet`** trong hướng dẫn đính kèm. Metadata của cả ba phiên chấm ghi `claude-sonnet-5-5`. Ba tiến trình CLI dùng effort `xhigh`, thư mục riêng chỉ chứa văn bản chấm, quyền Read và cùng thang điểm mô phỏng. Nhiệt độ không được công cụ báo. Chi phí ước tính do CLI ghi là **3,66 USD** cho ba review và **0,05 USD** cho lượt chỉnh định dạng tóm tắt. Đây là số CLI, không phải hóa đơn.
- Build sạch từ cùng 71 nguồn và xác nhận PDF review khớp từng byte. Bỏ số dòng trên bản sao, trích hai cột theo từng trang bằng `pdftotext` với 46 mốc trang, **6.371 dòng**. Cả ba đọc đủ **32 khối**. Người chấm chỉ xem văn bản. Người tổng hợp xem thêm PDF trang 1, 8, 9 và đối chiếu nguồn. Thân bài 8 trang, Limitations trang 9, References trang 10. [Kiểm lượt đọc](completion-checks.json) · [Kiểm PDF và ZIP](verification.json)
- Ba reviewer nhận cùng brief và hồ sơ D/M/U của vòng trước. Không gộp điểm người tổng hợp. Mức 20% là giả định calibrate trong brief, thang 1–5 theo file hướng dẫn.
- **Nhật ký điều chỉnh.** Đổi model từ Astra sang Sonnet theo yêu cầu, giữ brief ngoài metadata snapshot và đường dẫn. Trình điều phối báo lỗi liên kết settings giữa hai ổ trước khi reviewer bắt đầu, nên dùng ba tiến trình CLI riêng qua tài khoản đang có. Ba bản tóm tắt ban đầu vượt 5 câu. Gọi lại đúng Sonnet để rút mỗi tóm tắt xuống bốn câu, giữ nguyên điểm và phần còn lại. Lưu cả hai phiên bản. [Kiểm chỉnh định dạng](format-retry.json)

## 2. Điểm từng reviewer

| Thang | R1 · benchmark thực tế | R2 · phương pháp | R3 · người dùng kết quả |
|---|---:|---:|---:|
| Overall merit | 2 | 3 | 3 |
| Expertise | 4 | 3 | 3 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 3 | 3 | 4 |
| Evaluation | 3 | 3 | 3 |
| Presentation | 2 | 2 | 2 |
| Relevance to ACL | 4 | 4 | 4 |
| P(accept) | 25% | 35% | 30% |

## 3. Điểm tổng hợp

| Thang | Sonnet · 46 trang | Astra · 49 trang | Chênh mô tả |
|---|---:|---:|---:|
| Overall merit | 2,67 | 3,00 | −0,33 |
| Overall theo expertise | 2,60 | 3,00 | −0,40 |
| Expertise | 3,33 | 4,00 | −0,67 |
| Novelty | 3,00 | 3,00 | 0 |
| Technical soundness | 3,33 | 4,00 | −0,67 |
| Evaluation | 3,00 | 4,00 | −1,00 |
| Presentation | 2,00 | 3,00 | −1,00 |
| Relevance | 4,00 | 5,00 | −1,00 |
| P(accept) | 30% | 40% | −10 điểm phần trăm |
| Max − min Overall | 1 | 0 | +1 |
| Người bảo vệ bài, Overall ≥4 | 0 | 0 | 0 |
| Phản đối mạnh, Overall =1 | 0 | 0 | 0 |

Theo heuristic của file, 2,67 nằm vùng ranh giới và hạ một bậc trong mô phỏng do không có người bảo vệ. Thay model và snapshot cùng lúc nên các chênh điểm chỉ mô tả hai lượt, không định lượng tác động của sửa bài.

## 4. Điểm mạnh chung

| Điểm mạnh | Ai nêu |
|---|---|
| Kiểm spec bằng bộ nạp và grader thật. Probe A–D khớp 66.920 verdict, giải thích trường hợp kiểu số 0 làm sai phép tái dựng. | R1, R2, R3 |
| Cố định dự đoán và tách lọc câu khỏi đổi đáp án. Đếm số lượt được thêm/mất điểm làm rõ việc các đổi điểm triệt tiêu nhau. | R1, R2, R3 |
| Tái lập điểm công bố, gồm 684 verdict EvalScope và 5.700 đáp án GPT-4o từ HELM. Phiên bản MMLU-Pro cho ví dụ về cache và khóa thay đổi. | R1, R2, R3 |
| Quy trình tái lập ghim nguồn, phân biệt các tầng và công khai giới hạn của adjudication, mẫu và kiểm thử tool. | R1, R2, R3 |

## 5. Điểm yếu chung

| # | Điểm yếu | Mức | Ai nêu |
|---|---|---|---|
| 1 | **Bằng chứng vận hành mạnh nhất tập trung vào Redux.** Audit ba task chứng minh khác biệt về chấm. Các mức +1,37 và +0,77 là chấm lại dự đoán cũ cố định. Chưa đo một model hiện tại chạy đủ ba luồng nguyên bản với prompt/extraction thực. Hai log EvalScope cùng 342 câu, GSM8K cùng nguồn checkpoint và áp Platinum sau. | MAJOR | R1-W1, R2-W3/W4, R3-W1/W2 |
| 2 | **Bài bị dàn rộng.** Cả ba thấy phần grader audit rõ, nhưng census, matcher, linter, CLEAN, adjudication và phụ lục khiến người đọc khó biết chứng cứ nào phục vụ claim chính. Table 9 hữu ích khi tra gói tái lập nhưng tên trường JSON làm nặng thân bài. | MAJOR | R1-W5, R2-W1, R3-W6 |
| 3 | **Mức tác động lên thứ hạng chưa thuyết phục.** Đổi cách xử lý tie cho 8/3/4 đảo cặp về target và 13/10/11 về filtering. Mẫu 69 model thiên về vài họ. Mean theo 18 họ vẫn dương, +1,02/+0,64 điểm. Hiệu ứng trên panel cố định đo được chính xác. Suy rộng thứ hạng ra bộ câu hay tập model khác cần thêm giả định. | MAJOR | R1-W2/W3, R2-W2, R3-W2/W7 |
| 4 | **“Correct answers” vượt ý nghĩa phép đo.** Audit đo credit theo policy. 149/621 lượt tăng từ chấp nhận nhiều đáp án là fallback trên annotation prose. Điều đó là bằng chứng về grader thực thi, còn độ đúng của khóa cần kiểm khác. | MAJOR ở R3, MINOR ở R1/R2 | R1-W6, R2-W5, R3-W3 |
| 5 | **Census và linter giới hạn hơn kết quả chấm điểm.** Ngày, lượt tải và tên repository chỉ xác định phạm vi audit. Tham chiếu patch chia sẻ tín hiệu với baseline, ba ngưỡng phục vụ ba thiết lập, và chuỗi thí nghiệm chưa chứng minh bản vá đúng nghĩa. | MAJOR ở R1 về census, R3 về patch | R1-W4, R2-W6/W7, R3-W4/W5/W8/W9 |

Người tổng hợp tính lại từ ledger. Mean 18 họ là +1,01963 và +0,63987 điểm, khớp §5.3. Trong GSM8K strict, số câu chỉ một checkpoint được điểm là 47/42, 41/39, 40/40 qua ba bước. McNemar hai phía thăm dò cho p 0,672/0,911/1,000. Phép kiểm này không thay đổi phép so điểm mô tả trên hai bộ phản hồi. [Chẩn đoán](coordinator-checks.json)

## 6. Câu hỏi gộp cho tác giả

1. Trên một hoặc vài model sinh văn bản hiện tại, ba task native chấm thế nào khi đo cả prompt, trích đáp án và khóa? Phần riêng do giữ câu/đổi key lớn đến đâu?
2. Có thể tóm tắt mức thay đổi điển hình, biên theo họ model, tie rules và chênh giữa các model gần hòa không? Nếu dùng null hoặc khoảng bất định, mục tiêu suy luận là gì?
3. Chính sách còn đúng ở phiên bản harness nào? Task nào có tài liệu rõ về field được chấm? Ca công khai nào cho phép xác minh đủ các yếu tố trên?
4. Khi thu hẹp census về các bản thực sự có cơ hội và đưa rõ cơ chế lấy mẫu, kết luận nào vẫn hữu ích cho người chạy benchmark?
5. Nếu giữ patching như một đóng góp, độ khớp, số edit có hại và số trường hợp hoãn ở từng ngôn ngữ thay đổi thế nào dưới cùng một ngưỡng và bộ kiểm nghĩa độc lập?

## 7. Việc có khả năng tăng điểm nhất

1. **Đưa bài về một đóng góp rõ trong tám trang.** Nêu ngay việc cùng dữ liệu có thể tạo khác biệt về câu được tính và đáp án được điểm. Thu hẹp title/abstract theo độ phủ bằng chứng. Giữ GSM8K/MMLU-Pro như minh họa có phạm vi. Rút census ra khỏi luồng chính và cân nhắc dành linter, CLEAN, matcher cho tài liệu kỹ thuật riêng.
2. **Thêm một phép kiểm end-to-end có khả năng đối chiếu.** Chọn một checkpoint hiện tại, ghim cùng weights và ba harness, lưu prompt, đáp án trích và verdict. Báo hai kết quả tách rời: chạy task theo native và giữ cùng phản hồi để thay riêng policy. Thêm bằng chứng grader native ngoài Redux nếu giữ claim rộng.
3. **Đổi headline sang đơn vị đúng và hiệu ứng điển hình.** Dùng số lượt được tính đúng theo grader trên các cặp model–câu, báo mean, độ nhạy family/tie và chỉ đọc đảo hạng như các thay đổi quan sát được. Tách rõ mức nào tái lập từ log nguồn, mức nào kiểm từ ledger.

## 8. Đối chiếu từng cờ

Các mã trong bảng chỉ về review nguyên văn. Một dòng có thể gộp nhiều reviewer.

### 8.1 Xác nhận

| Trang | Cờ | Kết quả kiểm | Nguồn |
|---|---|---|---|
| 1, 5 | R1-C1, R2-C1, R3-C1 | Abstract thiếu mẫu số 391.851 cặp model–câu và dùng “correct answers” cho +3.004 credit ròng. Điều kiện đúng/sai của khóa để mở trong §3.1. | <file path="manuscript/sections/00_abstract.tex" /> <file path="manuscript/sections/06_results.tex" /> |
| 2 | R1-C3, R2-C8 | §3.1 dùng Platinum kèm trích dẫn nhưng chưa nói đây là phần `mmlu_math` nào. Định nghĩa rõ nằm ở phần nguồn trong phụ lục. | <file path="manuscript/sections/04_method.tex" lines="18-21" /> <file path="manuscript/sections/appendix_b_details.tex" lines="119-134" /> |
| 8–9 | R1-C6, R2-C7, R3-C3/C4 | Tên errata-lint có mô tả một mệnh đề và trỏ phụ lục nhưng lần đầu ở Discussion. CLEAN và ngưỡng $\tau$ cần nơi đọc định nghĩa ngay khi nhắc. Phần ở B.4 định nghĩa CLEAN trên tập phụ. | <file path="manuscript/sections/08_discussion.tex" /> <file path="manuscript/sections/10_limitations.tex" /> <file path="manuscript/sections/appendix_b_details.tex" lines="81-87" /> |

### 8.2 Hợp lý

| Cờ | Kết quả kiểm |
|---|---|
| R1-C2, R3-C2 | 57 file khớp byte giữa hai snapshot dùng trong audit. EvalScope hoàn thành trên local snapshot lấy từ ModelScope sau timeout. Hai lượt công khai không ghi revision. Giới hạn “trong audit” nên xuất hiện ở ngay câu mở. <file path="manuscript/sections/appendix_a_copies.tex" lines="52-56" /> <file path="manuscript/sections/appendix_b_details.tex" lines="9-12" /> |
| R1-C4, R3-C7 | +1,02/+0,64 ở 18 họ là đúng. Phụ lục cho range 18 họ và mean 17 họ. Cần dẫn ngay bảng/tệp tái lập cho cả hai cấu hình. [Tính lại](coordinator-checks.json) |
| R1-C5 | Lite thiếu đủ 100 trong bản copy. Chỉ 34 vào sampling pool tiếng Anh, 7 trong nhóm không có lượt lấy. Table 7 dùng ô absence mô tả. Giữ ngữ cảnh lấy mẫu giúp tránh suy ý định. <file path="manuscript/sections/appendix_a_copies.tex" /> |
| R1-C7/C8, R2-C4 | Tie rate là 12.886/393.300 ≈ 3,28%. Main báo 8 giảm còn 3, phụ lục thêm kết quả equal mass và filtering. Nên đọc range và giải thích giới hạn suy luận gần Table 3. Các số hiện tại khớp từng cấu hình. <file path="manuscript/sections/tab_harness_policies.tex" /> <file path="manuscript/sections/appendix_b_details.tex" lines="75-100" /> |
| R2-C2, R3-C8 | Nhóm native “Accept several” bao gồm fallback. 149/621 lượt tăng đến từ 4 hàng prose. Main có giải thích; nên hiện riêng nhóm fallback trong Table 4 hoặc summary. Bỏ fallback còn +0,7286 điểm trong B.4. <file path="manuscript/sections/06_results.tex" lines="45-65" /> |
| R2-C6 | Nhãn gốc có 106 hàng wrong-key, 100 được thay. Kiểm trực tiếp `redux2_all.parquet` thấy 5 hàng thiếu đáp án đề xuất và 1 đề xuất trùng khóa gốc. Số đúng nhưng cần nêu cách đối soát 106→100, 370→373. <file path="manuscript/sections/numbers.tex" lines="10-14" /> <file path="manuscript/sections/tab_harness.tex" lines="49-49" /> |
| R3-C5 | Table 9 được ghi là bản đồ kiểm offline, nhưng các ô “EvalScope responses” và “GSM8K replay” có thể gợi rằng script tải và chấm raw output. Thực tế verifier đọc ledger; script public replay chạy riêng. [Kiểm offline](verify-study.json) · [Replay GSM8K](gsm8k-source-replay.json) <file path="manuscript/sections/appendix_e_terms.tex" lines="5-12" /> |
| R3-C6 | “Chỉ năm” nói về 12 mục tất cả tệp ra sau bản cập nhật. Viết rõ “Of these 12” để phân biệt với 14 mục có bản cập nhật tải được. <file path="manuscript/sections/07_census.tex" lines="20-22" /> |

### 8.3 Loại khỏi danh sách lỗi

| Cờ | Vì sao |
|---|---|
| R2-C3 | Câu trước nêu rõ panel 100 model. Có 98 tăng, 2 hòa 64/74 verdict đổi. Con số “all 69” thuộc panel gốc. Việc ghi lại tên panel có thể làm câu độc lập hơn. <file path="manuscript/sections/06_results.tex" lines="95-95" /> <file path="manuscript/sections/appendix_b_details.tex" lines="68-72" /> |
| R2-C5 | 152 được thêm và 28 mất điểm trong 187 cặp trùng chữ. Còn 7 cặp cùng chữ không đổi điểm, đúng với code chỉ đếm discordance khi delta khác 0. Nên thêm 7 vào câu để đọc đủ. <file path="release/reproduce/rebuild_pro.py" lines="263-284" /> <file path="release/study/pro_grades.json" /> |
| R2-C9 | Bài ghi rõ mốc ±1 đặt sau và số 41 là mô tả dưới mốc đó. Không thấy claim equivalence. Việc giữ phần này trong bài là lựa chọn biên tập. <file path="manuscript/sections/appendix_b_details.tex" lines="100-104" /> |
| R2-C10 | Trần 5% là điều kiện chọn điểm trong sweep. Bài công bố setting frozen của census vượt trần (6,4–10,0%) và phạm vi năm bản dịch. Đây là giới hạn triển khai, không phải số liệu mâu thuẫn. <file path="manuscript/sections/appendix_c_lineage.tex" lines="18-23" /> |

## 9. So với vòng trước

| Vấn đề vòng Astra | Trạng thái trên snapshot mới |
|---|---|
| Thiếu phân rã theo môn | Đã thêm +1,4365 trong môn, −0,0649 do đổi trọng số, tổng +1,3716. Bổ sung cách tổng hợp native trên subject means. <file path="release/NATIVE.md" /> |
| Mẫu EvalScope nhỏ và sai khác phiên bản | Đã đối chiếu hai bản trên đủ 5.700 item với A–D. Hai hàng khác tập chấp nhận, ảnh hưởng 29 lượt điểm của panel 69. Log EvalScope công khai vẫn chỉ phủ 342 item cùng mẫu. Có thêm GSM8K đầy đủ phản hồi, áp Platinum hồi cứu. <file path="release/study/version_weights.json" /> <file path="release/GSM8K.md" /> |
| Global-MMLU-Lite và cơ hội census | Main dùng observed states, tách 5 GSM8K/7 successor. Composite score cũ chuyển thành đối chiếu lịch sử, Lite vẫn cần ngữ cảnh sampling ngay cạnh con số. <file path="manuscript/sections/07_census.tex" /> |
| Table gộp bị mô tả như từng bản/cạnh, CPU, ngưỡng, F1, công thức reweight và phạm vi phần cứng | Sửa chú thích bảng per-copy/per-edge, CPU/GPU, câu “same 5% cap”, ghi công thức và phạm vi một model. So bảng lineage từ bộ vector đóng băng cho Swahili 92,2 và no-anchor 95,8. 261 ô/macro kiểm khớp. [Kiểm đối chiếu](verification.json) |
| Nhãn 33 mục lineage “linked by the full cascade” | Vẫn còn. Mã đưa mục vào nhóm dựa trên membership/eligibility, còn bảng lineage chỉ ra nhiều cách ghép. <file path="manuscript/sections/tab_candidates.tex" lines="17-17" /> <file path="artifact/code/xfam_candidates.py" lines="142-153" /> |
| Trọng lượng linter | Main đã gọi là công cụ gắn cờ, các kết quả patch vẫn chiếm phần lớn phụ lục và gây kỳ vọng về một công cụ deploy. |

## 10. Gợi ý cho rebuttal hoặc bản sửa

| Phê bình | Câu trả lời có căn cứ hoặc việc cần bổ sung |
|---|---|
| Thiếu độ phủ vận hành | Dẫn 66.920 lượt kiểm native, 684 grade công khai và vết phần mềm trên cả 5.700 câu. Kèm mẫu chung và giới hạn hồi cứu. Đo lại task native hiện tại nếu cần kết luận về mức độ ảnh hưởng trong thực hành. |
| Thứ hạng có ý nghĩa đến đâu | Điểm của tập cố định có giá trị mô tả. Đưa 8/3/4 và 13/10/11 cạnh bảng rank; dùng discordance hoặc khoảng bất định đã định nghĩa nếu phát biểu vượt sang tổng thể. |
| Nội dung dàn trải | Trả lời hai RQ bằng một kết quả chính cùng hai minh họa. Giảm số khái niệm và chuyển tên trường JSON, benchmark lineage và patch sang tài liệu tái lập. |
| “Correct” và “automatic patch” | Dùng credited decisions và coi kết quả linter là ứng viên cần duyệt. Kiểm ngữ nghĩa song ngữ độc lập chỉ cần nếu bài tiếp tục đưa claim chất lượng sửa trên bản dịch. |

## Phụ lục. Tệp gốc và kiểm tra

- Review [R1](review-r1.md), [R2](review-r2.md), [R3](review-r3.md) với tóm tắt đúng định dạng. Phản hồi nguyên văn [R1](review-r1-original.md), [R2](review-r2-original.md), [R3](review-r3-original.md).
- [Brief R1](brief-executed-r1.txt), [brief R2](brief-executed-r2.txt), [brief R3](brief-executed-r3.txt), [hướng dẫn](review-guidelines.md), [văn bản đủ 46 trang](paper.txt), [PDF sạch](clean.pdf).
- [Kết quả JSON](results.json), [kiểm định dạng](format-retry.json), [kiểm lượt đọc](completion-checks.json), [kiểm PDF/ZIP](verification.json), [manifest](manifest.json).
- [Offline verifier](verify-study.json), [replay Redux/HELM](public-redux-source-replay.log), [replay GSM8K](gsm8k-source-replay.json), [tính lại trọng số họ và discordance](coordinator-checks.json).
