# ERRATA · Từ bản đính chính đến quyết định chấm

**Mục tiêu của bài** là xác định một thay đổi do benchmark công bố đi qua dữ liệu và phần mềm chấm như thế nào, rồi đo xem cùng một dự đoán được cho điểm khác nhau ra sao. Một tên benchmark hay một con số tổng hợp về mức tiếp nhận chưa đủ mô tả phép đo.

Tên bài hiện tại là *Do Benchmark Corrections Propagate? Tracing Published Fixes from Dataset Copies to Grading Decisions*. Gốc dự án là thư mục chứa tệp này. Đọc cùng `AGENTS.md` khi bắt đầu phiên. Ưu tiên điều người dùng yêu cầu nếu họ chủ động thay đổi định hướng.

## Hai câu hỏi chi phối nội dung

1. **RQ1. Bản sửa tác động tới quyết định chấm ở đâu?** Lần theo từng câu từ bản nguồn, annotation, bản sao thực nạp, bộ lọc, thứ tự lựa chọn đến tập đáp án được chấp nhận. Phân biệt phiên bản, cấu hình tĩnh, hành vi quan sát lúc chạy và bằng chứng sử dụng thực tế.
2. **RQ2. Khi giữ nguyên dự đoán, điểm thay đổi bao nhiêu?** Đo riêng thay đổi tập câu và thay đổi đáp án. Nêu mẫu số, trung bình có dấu, mức tuyệt đối lớn nhất, số lượt được thêm hoặc mất điểm, đối chứng và độ nhạy.

Ví dụ xuyên suốt là `elementary_mathematics/342`. Dự đoán B được lighteval chấm 0, EvalScope chấm 1, còn lm-eval tiếng Anh loại câu khỏi mẫu số. Chính sách tính điểm của hai task sau khác nhau dù cả hai được ghi nhận 100/100 theo tiêu chí chuyển tiếp cũ. Giữ ví dụ gắn với `analyses/redux-runtime/item-trace.json` và trace native.

**Trước khi thêm một bảng, thí nghiệm hay đoạn văn**, chỉ ra nó giúp truy vết quyết định, định lượng tác động hoặc kiểm tra một giải thích cạnh tranh nào. Nếu không trả lời được, chuyển sang tài liệu công cụ hoặc để ngoài thân bài. Tránh mở thêm hướng nghiên cứu chỉ vì đã có sẵn kết quả.

## Pipeline và giới hạn

- Kiểm tra `git status --short --branch` và commit hiện tại. Bản sửa này ở nhánh `paper/p02-cross-benchmark`, worktree 648f1a03. Các worktree có thể giữ dữ liệu và thay đổi cục bộ khác nhau. Bảo toàn sửa đổi của nhóm. Không dùng PDF của nhánh khác để xác nhận bản đang viết.
- Dùng mã câu và vị trí trong split, đối chiếu hash câu hỏi, lựa chọn theo thứ tự và khóa gốc. Hash câu hỏi có thể trùng. Giữ 14.042 câu full MMLU, 5.703 câu của kịch bản mở rộng và 5.700 câu Redux tách biệt. Ba hồ sơ Platinum ngoài Redux chỉ thuộc phân tích mở rộng.
- Dùng trace native và `evalscope-summary.json` làm chuẩn cho EvalScope. Replay Arrow cũ trả 95 do số 0 và chuỗi "0" khác kiểu. Giữ replay để giải thích lỗi. Báo 100/100 trên câu thay khóa, 100/370 trên cờ trong Redux và giữ 100/373 (26,8%) cho đối chiếu lịch sử. Ba câu ngoài bản cha không được tính là đã loại. Hai lần chạy end-to-end lighteval và EvalScope dùng predictor luôn trả A. Kiểm tra bổ sung gọi hàm chấm native A–D của cả ba task theo analyses/redux-runtime/NATIVE.md. Tổng 66.920 lượt kiểm, lm-eval EN chấm 5.330 câu và để trống 370 câu bị loại.
- 69 bộ dự đoán five-shot là đầu ra lưu sẵn. Không mô tả thành 69 lần chạy mới trên từng harness. Không gọi tăng điểm do đổi cách chấm là cải thiện năng lực. Không suy ra mọi đáp án đề xuất đúng.
- Kiểm kê 129 mục và 45 dòng task thuộc bảy họ chỉ cung cấp bối cảnh. Báo riêng kết quả sau phản biện cho 52 bản sau mốc tham chiếu. Bảng 3 tách khóa lưu trong bốn bản sao và đáp án được ba grader chấp nhận trên cùng 100 câu. Bảng 8 và danh mục phụ lục chỉ mô tả trạng thái quan sát được. Trong 47 Post (thuộc 120 Other) có 31 bản giữ trạng thái gốc ở mọi cặp, một bản tiếng Nga có khóa khác cả hai phương án, hai bản có khớp (ProX đã khớp ba khóa ở bản cha, bản Ả Rập một khớp qua embedding), không thấy bộ lọc đính chính có tài liệu, một có vắng mặt kế thừa, 10 có vắng mặt khác, 9 có hồ sơ chưa giải quyết. Các cột có thể giao nhau. Trong 12 bản có toàn bộ tệp mới hơn lần cập nhật, tách 5 GSM8K (3 giữ nguyên, 2 có câu vắng) khỏi 7 bản liên quan đến benchmark kế nhiệm (4 giữ nguyên, 3 có câu vắng). Điểm gộp chỉ để đối chiếu lịch sử ở phụ lục. Không suy từ trạng thái tệp ra quyết định chấm hay ý định người tạo. Kiểm từ release/study/post_outcomes.csv và post_sources.csv bằng release/reproduce/verify_study.py. Lite tiếng Anh có 34/100 trong tập 2.850, bảy ở nhóm không được lấy. Kỳ vọng 2,645 và xác suất không giữ câu nào 0,03966 nếu lấy đều trong từng nhóm môn và nhãn văn hóa. Chưa xác định chủ ý. Đối chiếu cũ trong phụ lục ghi 3/52 trước khi tách 2/5 Built và 1/47 Post. Lite chưa xác định khi xét lượng câu kỳ vọng còn lại. Giới hạn ở câu xác định có trong bản cha cho 2/52 (Built 1/5 và Other 1/47). Kiểm định một phía chung giữ nguyên phân loại. Các liên kết chưa giải quyết không được tính là loại câu. Dùng analyses/harmonised-removal/PARENT_AWARE.md và results-parent-aware thay cho số kiểm kê cũ. Phân biệt phiên bản kế nhiệm với sửa lỗi, cấu hình với lượt sử dụng, loại câu với thay khóa, sự vắng mặt với chủ ý.
- Đồng thuận LLM, CLEAN, virology, local models, đối chứng xếp hạng và thử nghiệm dịch là phân tích phụ. Đóng góp chính là nối từng đề xuất với câu được giữ và lựa chọn được grader chấp nhận, rồi tách hai hiệu ứng trên cùng dự đoán. Linter chỉ giúp tìm ứng viên cần kiểm tra khi audit bản sao. AUTO và độ khớp tham chiếu không chứng minh bản vá đúng nghĩa. Chưa có kiểm chứng nghĩa song ngữ độc lập. Không dùng các phiếu chưa xác minh nguồn gốc để ước lượng hoặc xác thực kết quả. Giữ disclosure và hồ sơ nội bộ, không đưa thống kê từ phiếu vào ZIP.
- Thân bài đi theo ba quyết định nối bản đính chính với điểm: phiên bản dữ liệu nạp (Revision), câu được tính (Counts) và đáp án được cho điểm (Credits). Bảng 1 xếp mọi chênh lệch điểm theo ba nhãn này và theo thứ tự các mục trong bài. Mục 6 đi theo thứ tự MMMU (chỉ RQ1), MBPP+, HLE, MMLU-Pro, LoCoMo rồi bản sao dữ liệu. Giữ thứ tự này khi sửa để người đọc không phải lật lại.
- Các phép phân rã và loại câu lệch được bổ sung sau phản biện. Ghi rõ lịch sử phân tích. Nếu có kết quả mới, kiểm từ nguồn và cập nhật đồng thời bài, phép kiểm và tài liệu này.

## Mốc đối soát của phiên bản hiện tại

| Kiểm tra | Mốc kỳ vọng |
|---|---|
| Nhóm câu | 5.330 ok + 100 thay khóa + 30 đa đáp án + 21 viết lại + 219 giữ khóa = 5.700 |
| Lọc | 5.700 → 5.330, +1,3716 điểm phần trăm trung bình, 2,1330 lớn nhất, 13 cặp đảo hạng |
| Đáp án | 5.679 câu, +0,7666 trung bình, 1,0917 lớn nhất, 8 cặp đảo hạng |
| Lượt đổi | 3.721 được thêm, 1.338 mất do thay khóa. Đa đáp án thêm 621, mất 0. Tổng 5.680/391.851 đổi phán quyết, ròng +3.004 |
| Giữ cùng tập ok | 5.330 câu, mọi quyết định trùng nhau |
| Bỏ 10 câu lệch sau chuẩn hóa | 5.690 → 5.321 còn 12 cặp đảo hạng. Tập chung 5.669 còn 5 cặp, trung bình +0,7680 |

## Bổ sung sau audit

- Lấy cực đại đầu tiên theo A–D. Trong 393.300 dự đoán có 12.886 lượt hòa ở cực đại. Trên 5.679 câu, chọn cực đại cuối hoặc chia đều cho các cực đại cho +0,7572 và +0,7618 điểm phần trăm, 3 và 4 cặp đảo hạng. Giữ khóa gốc cho bốn fallback với lựa chọn đầu tiên cho +0,7286 và 6 cặp. Đối chiếu mục sensitivity do release/reproduce/rebuild_scores.py sinh.
- Kiểm định chung còn 735 phép thử và 58 đạt. Task tiếng Anh nạp 5.330 câu, không tự loại câu nào. Mẫu số cơ hội bằng 0 để trống cả tỷ lệ và phân loại. GSM8K-Platinum còn 10 khóa và MBPP+ còn 378 cập nhật test. Tính đủ điểm cho mọi khóa chưa nối được trong khi cố định trọng số và mẫu số cho 4/52, chỉ là kịch bản độ nhạy.

Mốc null post hoc (release/PANEL.md, `reproduce/null_keys.py`, khối `null_keys` của verify_study.py): trên 100 câu thay khóa đơn, giữ lựa chọn và mẫu số 5.679. Chữ cái khác ngẫu nhiên cho +0,132 (69 model) và +0,116 (100 model); hoán vị khóa đề xuất trong cùng khóa gốc cho +0,205 và +0,188; quan sát +0,608 và +0,483; 100.000 lượt, seed 20261221, không lượt nào đạt mức quan sát. Hoán vị trong cùng môn và cùng khóa gốc (`stratified`) cho +0,363 (0,287 đến 0,441) và +0,297 (0,231 đến 0,365), không lượt nào đạt mức quan sát, nhưng chỉ 69 câu trong 15/44 nhóm đổi được, 31 câu còn lại luôn giữ nguyên. Không kiểm chứng khóa đề xuất đúng, không kiểm việc chọn 100 câu bị gắn cờ. Bỏ virology và college chemistry (chọn sau khi thấy số câu mỗi môn): 46 câu trên 5.484, quan sát +0,247 và +0,203, hoán vị +0,041 và +0,045, không lượt nào đạt mức quan sát. Hoán vị theo môn khi bỏ hai môn chỉ còn 15 câu đổi được và 192 cách, liệt kê hết: 1 và 2 cách đạt mức quan sát. Không dùng con số này làm bằng chứng mạnh.

## Đối chiếu bổ sung MMLU-Pro

Phân tích thăm dò sau phản biện, tách khỏi 45 task. Dùng release/PRO.md để kiểm từ nguồn công khai. Trong 12.032 ID, giữ 11.387 đầu vào trùng chính xác, 14 thay khóa. Chấm 138 lựa chọn mỗi task mỗi phiên bản, đồng nhất khi dùng chung dữ liệu. Trong 48 gói có 47 gói nối được cả 14 câu. 631 dự đoán khác null, 391 tăng và 64 giảm khi áp khóa mới. 180/187 cặp cùng chữ khác điểm trên 10 câu. Mọi cặp dùng lại cùng một gói có khóa mới. Không suy ra tần suất, phần mềm của tác giả hay ba cách xử lý ở một họ độc lập.

Kiểm tra bổ sung sau phản biện trên hai model trong ví dụ. Bảng TIGER-Lab 4c3b8b4 ngày 20/02/2026 khớp tổng và 14 môn cho từng model. GPT-4o (2024-08-06) dùng khóa cũ, 8.985/12.032 (74,68%), tính 66 null là sai. Đổi 14 khóa thêm 10 mất 3, thành 8.992 (74,73%). Gemini-3.1-Pro dùng khóa mới, 10.957/12.020 (91,16%), 17 null được đoán với seed 12345 và chỉ ID 1966 có điểm. Giữ cùng dự đoán, thay khóa cũ bằng mới cho 5 tăng và 6 giảm, từ 10.958 xuống 10.957, cả hai làm tròn 91,16%. Gói Gemini thiếu 6 câu engineering, 5 physics, 1 law chưa rõ nguyên nhân. Không gộp với null. Tái tạo cách tính tương thích từ đầu ra đã lưu, chưa biết lệnh gốc. Không gán hai hàng cho Lighteval, EvalScope hoặc Redux. Kiểm theo release/PRO.md.

## Độ nhạy theo môn và model

Sau phản biện, giữ 69 model ban đầu riêng với 100 model bổ sung theo release/PANEL.md. Kho gốc không lưu quy tắc tạo danh sách 76 ứng viên. Dùng 18 nhóm dòng model hoặc gộp Mistral và Mixtral thành 17. Bỏ virology cho hai trung bình thấp nhất (+1,046 và +0,417). Khi lấy 35 mức chênh nhỏ nhất sau mỗi lần bỏ môn, cận dưới là +0,714 và +0,327. Kiểm riêng tập bổ sung (+1,031 và +0,655). Đổi đáp án làm 98 model tăng và hai model không đổi tổng dù 64 và 74 lượt chấm khác nhau. Đây là phép kiểm trên các dự đoán khác cùng câu hỏi. Không khẳng định độc lập về checkpoint. Khi sửa, chạy lại release/reproduce/panel.py với --original và --extension trỏ đến hai thư mục Parquet đã kiểm hash.

## Can thiệp trường Redux sau phản biện

Xem release/NATIVE.md và release/reproduce/redux_fields. Hai task, năm điều kiện, 100 khóa đơn và 30 câu nhiều đáp án. Chỉ Lighteval theo sửa đổi trường gốc, chỉ EvalScope theo trường sửa. Xóa giá trị sửa cho EvalScope quay về khóa gốc. Lượt này chỉ kiểm Bonsai và HELM. Sau khi loại 21 câu viết lại và 10 lệch đầu vào, đổi khóa đơn cho +67 −19. Bỏ virology cho +23/5.572. Không gộp vào 66.920 phép thử nguồn. Dùng phép kiểm riêng cho can thiệp và từng môn.

## Đối chiếu công khai MMLU-Redux sau phản biện

Đối chiếu sau phản biện 15/12 theo release/NATIVE.md và release/reproduce/check_versions.py. Giữ task lm-eval EN, bỏ ba log ngoài. EvalScope 1.9.0 và bản audit cùng điểm trên 684 phản hồi dù khác một lần trích. Trên cùng snapshot 5.700 câu, hai hàng international law ngoài mẫu khác ba quyết định A–D. 1.9.0 cho thêm 29 lượt đúng trên 28/69 model. Phân rã lọc 69 model +1,4365 − 0,0649 = +1,3716 điểm. Panel bổ sung +1,1027 − 0,0714 = +1,0313. Không đồng nhất phép thử A–D với phản hồi công khai. Chi tiết ở release/study/version_weights.json.

Xem release/PUBLIC.md. Giữ EvalScope và HELM riêng với hai panel five-shot. EvalScope 1.9.0 lấy sáu câu đầu mỗi môn. Hai lượt công bố đúng 298 và 294 trên 342. Chỉ khôi phục 5 khóa đơn cũ còn 293 và 289. Cùng giảm 1,46 điểm trên mẫu này. Bỏ ba câu viết lại cho 292 lên 297 và 287 lên 292 trên 339. Bảng Redux dùng dự đoán HELM của GPT-4o có 4.788/5.700, khác tổng điểm HELM trên cùng tập con một câu. Theo nhóm của nghiên cứu, lọc tăng 2,14 điểm và thay đáp án tăng 0,93 trên 5.679 câu. Không chuyển dự đoán giữa lượt chạy. Khi đổi phép kiểm, chạy lại release/reproduce/public_redux.py với --cache theo PUBLIC.md.

Hai lượt Lighteval công khai đủ 5.700 câu (trường public_lighteval). LIMOPro ở §5.5, Random SFT chỉ ở B.1. Điểm công bố 0,4404 và 0,2356 khớp 2.510 và 1.343 câu đúng theo khóa gốc, lấy cực đại đầu tiên theo A–D. Trên 5.679 câu, đổi đáp án +54 −25 (+0,51) và +38 −25 (+0,23), lọc +0,56 và −0,20. Random SFT chọn A ở 5.614 câu nên không dùng làm bằng chứng chính. Kho thứ hai không có model card, chỉ gắn qua tác giả và điểm trùng. Không rõ phiên bản Lighteval. Không suy ra mức phổ biến. Chạy lại bằng release/reproduce/public_lighteval.py --cache.

## EvalScope 1.9.0 full runs (RQ2)

Keep our extension separate from the public 342-item runs above. Section 5.5 and Appendix B.1, Table 15 use fresh responses to all 5,700 items per model. Astezelex commit 31192fba supplied the protocol. We supplied Redux 372ea425 and regenerated the first six items per subject too. See release/FULL_EVALSCOPE.md. With only the 100 single keys changed, Bonsai and Qwen3.6 gain 53 and 51 hits on 5,700. Excluding 21 rewrites and including multiple targets gives 77/17 and 71/13 gains/losses on 5,679. Check python release/reproduce/verify_full_evalscope.py and python -m pytest -q release/test_full_evalscope.py. The full_evalscope field in verify_study.py uses paired grades. Keep raw responses private.

## MMMU · Tệp đáp án riêng (RQ1)

Mục 6 và phụ lục B.13, Bảng 31. Ca ngoài kiểm kê và ngoài chín cặp lịch sử. Giữ mẫu số RQ1 của Bảng 19. Tệp khóa InternVL lệch 2/847 khóa trắc nghiệm của MMMU 876ce5cb. Kiểm A–D trên hai câu sửa và hai đối chứng bằng các đoạn mã chấm của InternVL và SGLang. Tám phép thử trên hai câu sửa cho 0, 4, 0 bất đồng lần lượt ở dữ liệu cũ, dữ liệu mới và dữ liệu mới sau khi chỉ đổi tệp khóa. Đối chứng 0/8 cả ba lần. Không đo điểm model, không thêm dòng điểm vào Bảng 1. Xem release/MMMU.md để dựng lại từ tệp công khai.

## MBPP+ · Chọn bộ test trên cùng tệp (RQ1 và RQ2)

Mục 6 và B.12, Bảng 29. Hai task cùng chỉ định MBPP+, kiểm với cùng 378 bản ghi HF b2d74c91. Redux có hai khóa trong cùng bản ghi. MMMU dùng tệp khóa riêng. MBPP+ là benchmark kế nhiệm có test mở rộng, tách khỏi 9 cặp lịch sử trong phép tìm khóa. Giữ nguyên chương trình từ 3 kho Qwen cùng người đăng và 6 kho khác. Báo cáo riêng hai nhóm. Không coi là 3 checkpoint độc lập hoặc chạy lại toàn bộ harness. Hai đường chấm gốc dùng backend thực thi Docker cục bộ. Với cách trích chung, lm-eval và đối chứng 3 test của EvalScope khớp cả 1.134 lượt Qwen. Điểm theo bốn điều kiện là 948, 948, 950, 796. So hai grader, mất 153 thêm 1 trên 80 ID, −13,40 đpt. Trong 151 lượt chỉ trượt sau khi thêm test mở rộng, 111 lỗi assertion, 38 lỗi khác, 2 quá giờ. Hai lượt mất do test cơ bản thứ tư và một lượt thêm nhờ import. Trích nguyên bản −8,38 đpt. Nhóm chuyển giao 6 kho MBPP trên 83 ID tính riêng. Không coi mức giảm là bằng chứng mọi test đều đúng.

Nhóm thêm gồm Claude Haiku 4.5, Gemini 2.5 Flash-Lite, GPT-4o mini, Kimi-K2, DeepSeek-V3.1 và Llama 3B SFT bước 13. Giữ prompt riêng, cố định chương trình cho mọi đường chấm. Bốn điều kiện 1.928, 1.928, 1.929, 1.632 trên 2.268 lượt. Giữa hai grader mất 296 trên 100 ID, không thêm, −13,05 đpt. Cùng EvalScope chỉ thêm test mở rộng mất 297, −13,10 đpt. Sau khi nạp NumPy đúng như code_eval, ID 721 của GPT-4o mini qua 3 test, vẫn trượt bộ đầy đủ. ID 300 của DeepSeek-V3.1 đổi khi thêm import và test thường. Đảo thứ tự 2/15 cặp kho là hậu nghiệm, một cặp hòa ở nhóm 373 ID qua đối chứng tham chiếu. Không suy ra xếp hạng model. Hai kho DeepSeek phụ và 507 dòng PPE tách riêng.

Bảng 30 dùng ba kho greedy cùng nguồn, 1.134 lượt MBPP+ và 492 lượt HumanEval+. Thứ tự lm-eval, EvalScope, OpenCompass cho 1.015/868/858 và 417/429/423 lượt đạt. Chạy evaluator OpenCompass với EvalPlus 0.2.1 tương thích. MBPP+ chỉ cần qua test bổ sung, thêm 7 lượt so với yêu cầu qua cả hai. Trên HumanEval+, lm-eval và EvalScope chạy cùng script, 12 bất đồng đều trong 14 lượt hết giờ của lm-eval. Không áp kết luận lặp ba lần của Bảng 29 sang Bảng 30.

Chạy cả hai verifier MBPP+ bên dưới và python -m pytest -q release/test_mbpp.py. Xem release/MBPP.md để đối chiếu riêng 3.144 và 3.909 dòng với tệp công khai, ngoài ba đối chứng mỗi lượt. Mặc định tính từ điểm đã lưu. Muốn chạy lại chương trình, theo mục "Run the programs again" trong MBPP.md (WSL và Docker, release/reproduce/mbpp_exec/run.py), không chạy chương trình trên máy chủ. Ghép theo số thứ tự ba lượt lm-eval nạp NumPy ngày 26/12/2026 với ba lượt EvalScope ngày 24/12/2026. Mỗi lượt đối chiếu 5.376 cặp bài–chương trình khác nhau cho đủ 28.236 phán quyết (4 điều kiện × 7.059 dòng, gồm 4.536 dòng của Bảng 29 và 2.523 dòng bổ sung), khớp toàn bộ ledger đã sửa. Cả ba lượt lm-eval chỉ đổi một dòng so với bản cũ (721). Tóm tắt ở release/study/mbpp_repeats.json. Ba lượt cùng một máy nên chỉ nói về độ ổn định, không nói về sandbox khác. Không đưa lời giải, phản hồi hay nội dung bộ test vào ZIP.

## HLE và tập trung theo môn

Theo release/HLE.md. HLE-Verified v1 ghi 641 Gold. Dữ liệu đã ghim khớp số lượng của v4 với 668 Gold (575 văn bản và 93 hình), 1.143 Revision và 689 Uncertain. Xuất 668 ID Gold và 89 ID đổi khóa bằng `python release/reproduce/hle/replay.py --membership-only --cache-dir "$HOME/.cache/huggingface/hub" --out hle-output`. Không suy danh tính các câu đổi nhóm qua hai phiên bản. RQ1 dùng HLE cho cơ chế lọc trong phần mềm. Inspect Evals và gbench cùng revision, 668 và 2.500 câu. Tắt bộ lọc Gold khôi phục đủ 2.500. HLE-Verified là audit bên thứ ba, bộ lọc là chọn tập con, không gọi là đính chính. RQ2 áp bộ lọc lên 42 cấu hình ZenMux, 2.158 xuống 575 câu văn bản, 6,26% lên 11,06%, +4,80 điểm phần trăm, 50/861 cặp đảo. ZenMux công bố loader riêng. Không gán các lượt lịch sử cho framework nào. Giữ riêng bằng chứng loader và phép tính điểm.

RQ2 còn chấm lại khóa HLE trên 89 câu trắc nghiệm văn bản trong Revision, khớp nguyên đề và thứ tự lựa chọn. Cả hai khóa là chữ cái đơn và dùng cùng cách so khớp với lựa chọn đã trích của ZenMux. Trên 42 cấu hình có 283 lượt đúng theo khóa CAIS, 2.177 theo khóa sửa và 72 cặp không trích được, giữ mức đóng góp bằng nhau. Chênh lệch +1.894 lượt đúng tương đương trung bình +2,09 điểm phần trăm trên 2.158 câu mỗi cấu hình khi giữ các phán quyết còn lại cố định. Đọc trường hle.keys và tái lập theo release/HLE.md. Đây là phép đổi khóa riêng, không cộng với hiệu ứng lọc Gold và không đại diện cho chuyển toàn bộ sang HLE-Verified. Kiểm thứ hạng (hle.keys.rankings) giữ phán quyết ZenMux ở 2.069 câu kia, rồi chấm cùng một cách trích bằng hai khóa trên 89 câu. Không lấy tổng phán quyết trừ điểm chữ cái, vì phán quyết cho 285 và chữ cái cho 283 (mốc 44 cặp trước đây trộn hai cách). Chữ cái của judge +2,09 và 43/861 cặp đảo, Evalchemy +2,08 và 48, AlphaDiana +0,97 và 59. Chỉ 11 cặp đảo ở cả ba, 96 ở ít nhất một. Hai cách đầu giữ thứ tự mười cấu hình đầu, AlphaDiana thay một. Khi mỗi cách trích chấm luôn 394 câu không đổi khóa (`consistent`, 483 câu), số cặp đảo là 45, 39 và 31, không cặp nào đảo ở cả ba. Chỉ giữ phản hồi mà cả hai bộ trích cho lựa chọn hợp lệ (`both_valid`) còn 69, 67 và 69 cặp, 67 ở cả ba, tăng +0,96, nhưng chỉ giữ 1.865/3.738 và 9.022/16.548 phản hồi nên không coi là xếp hạng tốt hơn. Thân bài dùng bộ 483 câu. Kết luận trong bài là mức tăng trung bình, không phải từng cặp đảo hạng.

Hai bộ chấm HLE (trường hle.graders, study/hle_graders.json). Evalchemy 70ede69c nạp cais/hle, AlphaDiana 1ae085fc nạp HLE-Verified. Nhận cùng chữ cái, hai bên trái nhau 2.460/3.738 lượt trên 89 câu đổi khóa và 0/16.548 trên 394 câu không đổi khóa. Chỉ dùng chế độ chữ cái trong thân bài. Phản hồi thô lẫn khác biệt về cách trích, chỉ để ở phụ lục. Hai bên đọc hai kho khác nhau, nên không gọi là bất đồng trên cùng snapshot và không gọi đây là cách framework xử lý đính chính.

Virology giữ 33 và hóa đại học 21 trong 100 khóa thay. Bỏ cả hai còn 5.484 câu, đổi đáp án +0,375 và +0,345, chỉ thay khóa +0,247 và +0,203, lọc +0,889 và +0,672 trên panel 69 và 100. Lấy mẫu lại theo môn chỉ mô tả độ nhạy theo thành phần môn, không gọi là khoảng tin cậy. Trường subject_concentration và hle trong verify_study.py. Bài chỉ có Redux cho cơ chế nhận đáp án khác nhau trên cùng snapshot.

Phụ lục B.4 và release/SECOND_CASE.md ghi 6 cặp từ bảng tìm kiếm và 3 cặp từ các đối chiếu bổ sung. Trong 4 cặp kiểm được trên cùng dữ liệu, hai cặp chỉ so đáp án đích. Hai cặp chấm có kiểm soát đều đồng ý (MMLU-Pro trên từng revision và HLE gốc với đầu vào chuẩn hóa). Không tính 35 dòng task ngoài MMLU thành 35 cặp. Chưa rõ tổng số cặp đã tìm trong lịch sử.

### Mẫu số của RQ1 (Bảng 19, trường task_pairs)

Từ 45 task có 139 cặp cùng họ benchmark, 124 cặp khác framework, 3 cặp mà cả hai bên còn giữ câu có hai khóa cạnh tranh, và đúng 1 cặp cùng snapshot là EvalScope với lighteval trên Redux. Cặp này nhận chữ khác nhau ở cả 100 câu. Viết là một trên một cặp có cơ hội, không viết thành tỷ lệ phổ biến, và không coi 123 cặp kia là đồng ý. Phân loại từng task nằm ở release/study/task_screen.csv, do đọc mã nguồn đã ghim. Không gộp với chín cặp lịch sử.

## LoCoMo và phạm vi so sánh

Giữ Redux làm ca chính, HLE kiểm bộ lọc trong phần mềm, MMLU-Pro kiểm ảnh hưởng phiên bản. LoCoMo là phụ trợ, một đoạn trong thân bài. Theo release/LOCOMO.md đối chiếu các tệp công khai, chạy verify_study.py cho trường locomo. RQ1 dùng cùng 99 cờ của cộng đồng ở Feather (sound loại) và EverOS (chấm lại). Chưa xác minh chủ benchmark tiếp nhận. Không đồng nhất số tổng hợp EverOS với tác động riêng của khóa sửa. RQ2 cố định mọi phán quyết trên năm cấu hình Memanto, bốn Narva và một Caura (GPT-4o), 11.412/15.400 lên 11.086/14.410, +2,83 điểm phần trăm. Đổi judge Caura cho +2,81. Loại lần lượt một hội thoại cho +2,66 đến +3,02. Không coi đây là mười mô hình độc lập. Các phép chấm lại GSM8K, SVAMP và CMIMC dưới đây chỉ giữ trong gói đối soát.

## GSM8K và Platinum

Xem release/GSM8K.md. Hai checkpoint 120 và 135 cùng nguồn, mỗi checkpoint dùng chung phản hồi cho hai cách trích. Với strict, lợi thế của 120 giảm từ 5 xuống 2 sau khi bỏ 110 câu rồi về 0 sau khi sửa 10 khóa. Với flexible, 135 luôn dẫn 9 câu. Chỉ chấm lại hồi cứu, không suy ra người chạy đã dùng Platinum. Khi thay đổi phép kiểm, chạy python release/reproduce/gsm8k.py với requests và pyarrow để kiểm từ nguồn.

## Đổi đáp án ngoài MMLU

Xem release/CROSS_BENCHMARK.md. Hiệu ứng chỉ thay khóa MMLU-Redux là +0,6081 điểm phần trăm, tách khỏi +0,7666 khi tính cả đa đáp án. SVAMP-Platinum giữ 273 câu của bản bài báo, 25 model, 6.825 phản hồi. Thay 3 khóa cho +65 −9 và +0,8205 điểm phần trăm. CMIMC 2025 câu 7 đổi từ 930 sang 932 trong hai revision. Inspect ghim cũ, NeMo không ghim và main lúc kiểm tra dùng khóa sửa. Trên 140 phản hồi câu 7, thay khóa cho +10 −38. Trên 39 đề khớp và 35 cấu hình có bốn phản hồi mỗi câu, chỉ tái chấm câu 7: 4.266 thành 4.238 trên 5.460, −0,5128 điểm phần trăm. Câu 23 bị viết lại nên bỏ. Giữ phán quyết archive trên 38 câu còn lại. Kiểm bằng python release/reproduce/verify_external_keys.py và lệnh tái lập từ nguồn. Không đưa phản hồi thô vào ZIP.

## Qwen2.5-14B-Instruct trên ba task Redux

§5.4 và B.5 dùng cùng checkpoint cf98f3b3, ba loader và grader gốc, chung Transformers, chỉ chọn A–D. Đây là kiểm tra RQ2 trên một checkpoint. Không suy ra hiệu ứng riêng của cách viết prompt, thiết lập CLI mặc định, sinh tự do hay đảo hạng. Tách khỏi hai panel five-shot và hai lượt công khai. Tệp release/QWEN14.md mô tả cách dựng. Trên 5.669 câu khớp sau chuẩn hóa, giữ lựa chọn Lighteval cho 4.539 lên 4.599, giữ lựa chọn EvalScope cho 4.373 lên 4.431. Lọc riêng bằng lựa chọn Lighteval cho 4.564/5.700 lên 4.384/5.330, dùng lựa chọn lm-eval cho 4.324/5.330. Xem release/reproduce/verify_qwen14.py. Không đưa dự đoán thô vào ZIP.

## Bảy checkpoint sinh đáp án cho RQ2

Phân tích bổ sung sau phản biện, tách khỏi panel likelihood và lượt Qwen ba task. Xem release/SAMPLED.md. Trên 7 × 5.700 câu, 30.911 ca nhất trí, 8.989 dùng lời giải gồm 99 ca giới hạn dòng cuối. Công khai việc thử lại 28 ca, trong đó 18 ca lấy lại ba phiếu và 5 ca Olmo có bước riêng. Trên 7 × 5.679 câu giữ nguyên lựa chọn, 27.520 lên 27.872, thay khóa +418/−131 và đa đáp án +65, ròng +0,8855 điểm phần trăm, không đảo hạng. Lượt đầu giữ 2.300 ca không hợp lệ trong mẫu số cho +0,8352. Chấm lại theo mask, không suy ra điểm mặc định của harness. Chỉ đưa phán quyết nhị phân và thông tin cách chốt vào ZIP. Kiểm bằng python release/reproduce/verify_sampled.py và python -m pytest -q release/test_sampled.py.

## P1.1 · Phân rã theo model và cặp đảo hạng

Xem release/PANEL.md. Từ thư mục gốc chạy python release/reproduce/mechanisms.py --original ORIGINAL --extension EXTENSION --export OUT với hai thư mục Parquet đã ghim. Kiểm 20 dòng gồm 4 chính sách so với khóa gốc trên 69/100 model (5.679 câu, 5.582 khi bỏ virology) và bảy checkpoint (5.679 câu). Thay khóa làm giảm điểm 4/69 và 14/100. Khi kết hợp, bốn model đầu tăng, trong 14 model sau có 12 tăng và hai hòa. Khôi phục bốn khóa ở câu fallback làm hai model hòa này giảm bốn lượt mỗi model. Fallback thuộc nhóm nhiều đáp án. Chỉ xét đảo hạng do đổi đáp án trong 69 model. Với biên điểm chia đều, 12 đơn vị là một lượt đúng kỳ vọng. Bảng 22 ở B.6 và bảng 27 ở B.11.

## P1.2 · Kiểm tra bản sao và linter

Bảng 8 chia 47 Post thành 27/6/6/8. Kiểm nhóm bằng release/reproduce/verify_outcomes.py qua verify_study.py. Khối lịch sử Bảng 24 dùng V1 ở ngưỡng 0,62 cho 2.611 yêu cầu đầy đủ của bảy bản dịch, khớp tham chiếu tự động 2.385 và bỏ qua 211. Mốc 0,65 riêng có 2.335 khớp và 262 bỏ qua. Chênh lệch gồm một lần xóa nhầm hàng tiếng Hindi. Không chuyển ngưỡng mặc định sang phép ghép của census. Kiểm cả lệnh không truyền --tau và --tau 0.62. Không dùng W2/W5 làm bằng chứng.

## Bản sao của bên khác · luật MEXMA phủ quyết

Phụ lục B, Bảng 25, đọc release/COPIES.md. 100 relabel Redux trên 53 bản dịch (okapi 31, EU-MMLU 16, FreedomIntelligence 6). CLI --translated dùng Harrier và MEXMA ở 0,55. Harrier đề xuất. MEXMA chỉ phủ quyết khi đề xuất dòng hoặc lựa chọn khác. Chọn trên 13.000 yêu cầu phát triển, cùng 100 đính chính. Bảng 25 tính từ các đề xuất đã lưu. Tách candidate và written vì CLI còn kiểm điều kiện ghi tệp. Xem release/study/veto_development.csv. Trên 47 bản có ID: 3.181 khớp và 10 lệch, V1 MEXMA 0,62 là 3.025 và 7. Sáu bản không ID do Gemini chấm: 561/4 so với 558/2. Viết là vá được nhiều hơn, không viết là an toàn hơn. Không gộp với panel Global-MMLU, không đưa vào thân bài như bằng chứng cho RQ1 hay RQ2. Kiểm bằng python release/reproduce/verify_copies.py và python -m pytest -q release/test_copies.py.

Đối chứng hậu nghiệm B.8, Bảng 25 giữ nguyên 4.700 yêu cầu của 47 bản có ID và hai ngưỡng đã có. Ba hàng đánh sao là Veto 0,62, Harrier 0,55 và MEXMA 0,55. Ở 0,62, Harrier 3.120 khớp/15 lệch, Veto 3.117/9. Ở 0,55, Harrier 3.185/18, Veto 3.181/10, MEXMA 3.124/10. So cùng ngưỡng, Veto chặn lần lượt 6 lệch và 3 khớp ở 0,62, 8 lệch và 4 khớp ở 0,55. Giữ Veto rồi hạ ngưỡng cả hai encoder từ 0,62 xuống 0,55 tăng ròng 64 khớp và 1 lệch. Xem post_hoc_with_item_ids trong verify_copies.py cho số thêm và mất. Không thay đổi tiêu chí đã chốt, không mở rộng các hàng đối chứng sang 6 bản chỉ có phiếu cho hai cấu hình ban đầu.

Kiểm tệp B.8 riêng bằng python release/reproduce/verify_writes.py. CLI chạy lại ở 0,55 trên 53 bản, 21 yêu cầu khác về việc có đề xuất trước bước ghi. So trong cùng lượt mới. Nhóm ID ghi 1.980/3.179 đề xuất, lệch một dòng Hungary. Nhóm Gemini ghi 374/565, cả 374 khớp phiếu cũ. Chặn 13/14 lệch, 1.376 khớp và một chưa rõ. Xem release/COPIES.md và release/study/third_party_writes.json. Không suy ra độ chính xác ngữ nghĩa.

### Kiểm tra mù câu và phương án (B.8, Bảng 26)

Dùng python release/reproduce/verify_translations.py và release/test_translations.py. Ghép phiếu đã chuẩn hóa trong release/study/translation_checks.csv với lượt ghi tệp, tách 3.744 đề xuất khỏi 300 bẫy. Hai cấu hình CLI và API dùng cùng Gemini 4 Hydrogen và Claude Haiku 5.5, Gemini 4 Neon phân xử. GPT-6.1 Terra chấm riêng. Lần lượt bác 12/6/10 trong 2.354 bản ghi và 58/41/56 trong 1.390 đề xuất bị giữ. Nhận nhầm 1/0/13 bẫy. Cả ba cùng bác hai trong 21 bản ghi từng bị bác, 21 bản này thuộc 15 câu nguồn và đều khớp tham chiếu cũ. Có 88 câu nguồn trong nhóm ghi. Đây là kiểm tra độ nhạy sau Veto, không xác nhận độ chính xác ngữ nghĩa, tính đúng khóa hay hiệu quả riêng của Veto. Xem release/COPIES.md. Không đưa văn bản benchmark, prompt chứa câu hoặc câu trả lời thô vào ZIP.

## Mẫu số và đối chứng sau vòng A562D821

- Bảng 9 dùng cờ của nguồn. Riêng lm-eval Spanish nạp 100 câu abstract algebra, 11 cờ Redux, 10 cờ nội bộ vì index 21 đổi thành ok, năm khóa thay, 11/11 vẫn chấm khóa gốc. Phân biệt 370 cờ nguồn trong toàn bộ bản sao. Xem release/SECOND_CASE.md và task_pairs.spanish_task. Sinh riêng bằng python -c "import sys; sys.path.insert(0, 'artifact/code'); import make_tables as m; m.tab_harness()" khi đã đặt ERRATA_ARCHIVE.
- Bảng 4 dùng trọng số từng câu. B.7 có 8 cặp trên 5.679 câu chung. Hai so sánh phụ giữ nguyên chữ theo vị trí cho cả 21 câu viết lại có 5 và 16 cặp, xem harness_policies.reused_letter_swaps. §5.3 báo cả +0,041 và +0,192 so với +0,247 cho 46 câu thay trên 5.484 câu, chỉ 15 khóa có thể hoán vị cùng môn và khóa gốc.
- A.2 tách 5 bản GSM8K đủ ngày. 4 bản giữ 10/10 câu có khóa mới, 1 bản thiếu cả 10, tức 40/50 cặp câu–bản sao, 370/380 khi lặp qua 38 cấu hình. Xem census.observed_outcomes.dated_gsm8k. Không suy ra ý định.

## Đối chiếu sau C378F6E8

- Bảng 19 và release/SECOND_CASE.md. python release/reproduce/verify_tasks.py --pairs phân loại hậu nghiệm cùng 124 cặp. 70 cùng biến thể. Giữ câu 57 = 46 cùng + 2 khác (Redux EN) + 9 proxy. TruthfulQA cập nhật tại chỗ 14 = 9 cùng trạng thái + 5 proxy. Khóa 3 = 1 khác + 2 khác ngôn ngữ. Plus 6/6 cặp có ít nhất một phán quyết khác trên chương trình cố định. Không suy ra 6 cặp chọn bộ test khác nhau. Các hàng giao nhau, chỉ xét dữ liệu vào cho hai hàng đầu. Không suy ra tần suất hay nhập thêm MMMU.
- Phân rã null_keys.panels[].decomposition sau khi ghép môn và khóa gốc. Giữ 5.679 câu, dùng kỳ vọng chính xác theo tần suất đề xuất. Hai môn chiếm 78,3% và 75,5% phần vượt kỳ vọng ở hai panel. 31 khóa bất động góp ròng 620 và 596 lượt vào cả hai vế. Không lẫn với phân tích bỏ môn (5.484 câu) hay thay đổi tổng cộng khi cho đa đáp án.

## Ba kiểm tra hậu nghiệm sau lượt A100

- RQ2, §6 và B.2. So từng phán quyết ZenMux với chữ cái đã trích, 3.736/3.738 trùng khi dùng khóa gốc. Mất hai, không thêm. So với phán quyết lưu, thay bằng chấm khóa mới thêm 2.177, mất 285 (+2,087 điểm trên 42 × 2.158), so giữa hai khóa cùng cách trích là +2,090. Hai phép đều giữ các câu khác cố định. Xem hle.keys.against_saved, release/study/hle_verdicts.csv và release/HLE.md. Không suy ra judge sẽ trích giống hệt khi thấy khóa mới.
- A.2, census.observed_outcomes.sensitivity và release/study/post_linkage.csv. Trong 47 Post chỉ hai bản phụ thuộc trực tiếp vào embedding. Bỏ hai bản còn 45 (31 giữ nguyên, 1 khớp), bỏ thêm bốn bản ghép vị trí còn 41 (28 giữ nguyên, 1 khớp). Khớp duy nhất là ProX đã có ở cha. Bỏ hai bản ghép qua Pro còn 39, 0 khớp. Lọc riêng theo ID, bỏ hai bản từng phải nối lại bằng nội dung còn 12, 0 khớp. Chỉ tính từng liên kết MMLU trực tiếp theo ID có kết quả, không lấy bốn liên kết đã sửa, còn 6.117 lượt đều giữ khóa gốc. Không đánh đồng với 5 bản GSM8K đủ ngày. Rà 17 kết quả từ khóa tại 8 bản không cho thấy cam kết áp dụng đúng bản sửa. Xem analyses/harmonised-removal/PARENT_AWARE.md.
- B.8, verify_writes.py, source_union. Trong lượt CLI mới, 14 bất đồng ở đề xuất thuộc 11 câu, high_school_biology/114 có ba, virology/62 có hai. Có ghi trên ít nhất một bản ở 88/100 câu. Hàng khớp cấu trúc hay phiếu LLM chưa xác nhận đúng ngữ nghĩa. Không lấy 5.300 làm số đính chính độc lập.

## Kiểm tra trước khi bàn giao

Chạy từ gốc worktree. Đặt ERRATA_PREDICTIONS trỏ đến thư mục 69 tệp Parquet của panel gốc để chạy kiểm thử tái chấm. Đặt `ERRATA_ARCHIVE` trỏ tới thư mục `artifact` đầy đủ nếu dữ liệu lớn nằm ở checkout khác. Kiểm tra cùng revision và các hash trước khi đối chiếu. Cần Python với `release/requirements-lint.txt`, pypdf, statsmodels, latexmk, BibTeX và pdftotext. Các lệnh dưới dùng PowerShell.

```powershell
python analyses/redux-runtime/check_redux_pipeline.py --archive "$env:ERRATA_ARCHIVE"
python release/reproduce/verify_study.py
python release/reproduce/verify_mmmu.py
python release/reproduce/verify_mbpp.py
python release/reproduce/verify_mbpp_extra.py
python release/reproduce/verify_plus.py
python release/reproduce/scoring_manifest.py --out "$env:TEMP/redux-scoring-manifest.json"
python release/reproduce/verify_linter_default.py
python release/reproduce/verify_translations.py
python -m pytest -q artifact/code/test_errata_lint.py
python -m pytest -q release/test_copies.py release/test_write_copies.py release/test_translations.py release/test_mmmu.py release/test_mbpp.py release/test_full_evalscope.py release/test_mechanisms.py release/test_null_keys.py release/test_scoring_manifest.py release/test_second_case.py release/test_tasks.py release/test_hle.py release/test_sampled.py release/test_qwen14.py release/reproduce/redux_fields/test_fields.py release/test_panel.py release/test_pro.py release/test_public_redux.py release/test_gsm8k.py release/test_release.py release/test_reproduce.py release/test_rebuild_redux.py release/test_rebuild_scores.py artifact/code/test_evalscope_runtime.py analyses/redux-runtime/test_native_probe.py analyses/harmonised-removal/test_parent_aware.py
python release/build_release.py --check
python manuscript/check_submission.py --archive "$env:ERRATA_ARCHIVE"
```

Bảng 4 chỉ giữ hai phép so chính, đối chứng và cận cho 21 câu viết lại. Phép so EvalScope với lm-eval không còn trong bảng. Tạo riêng bằng `python artifact/code/make_tables.py --policies`. Đọc release/SCORING_MANIFEST.md khi đổi quy tắc xuất. Kiểm 17.100 quyết định và phân biệt bốn fallback khi thiếu đích với một câu ghi rõ chấp nhận cả bốn.

Đường kiểm mặc định chạy được khi vắng cả adjudication_votes.csv và model_vote_summary.json. Chỉ khi kiểm ví dụ lịch sử mới chạy `python release/reproduce/verify_study.py --include-model-votes` và `python -m pytest -q release/test_model_votes.py`. Đọc release/README.md để gắn phiếu vào ví dụ MMLU bằng tham số --adjudication. Các phiếu không xác minh tính đúng của khóa.

Script đầu cần 69 file Parquet riêng. Thêm `--out release/study/grading_changes.csv` chỉ khi chủ động tái sinh bảng đếm. `python analyses/redux-runtime/plot_policy_effects.py` tạo lại hình theo model. Chạy python artifact/code/make_tables.py --outcomes để dựng riêng Bảng 3, Bảng 8 và danh mục bản sao từ dữ liệu công khai. Dựng lại bảng và hình kiểm kê sau khi tái sinh ledger bằng python artifact/code/make_tables.py --census và python artifact/code/plot_propagation.py. ZIP công khai kiểm chữ ký A–D từng câu, nhóm cơ hội và số tổng hợp. Để kiểm độc lập, chạy chuỗi lệnh trong release/README.md từ ZIP giải nén. release/REDUX.md dựng lại 5.700 liên kết, 10 câu lệch và 17.100 dòng đối chiếu. release/NATIVE.md dùng mã harness đã ghim. release/SCORES.md tải lại các lượt chấm công khai, kiểm hash của 69 bộ log likelihood và tính hai phép so. Mốc revision của các kho dự đoán được truy lại sau khi thu thập.

Biên dịch sạch `manuscript/main.tex` ở chế độ review. Kiểm PDF mới bằng mắt, đặc biệt trang 1, bảng chính, biểu đồ và trang 8–9. Phần Discussion and Conclusion phải kết thúc trên trang 8, Limitations bắt đầu trên trang 9. Không co font, đổi lề hoặc để một trang trống. Kiểm lỗi LaTeX, trích dẫn, ẩn danh và ZIP giải nén. Chỉ phát hành nội dung trong manifest. Không đưa ghi chú nội bộ, danh tính, đường dẫn máy, dữ liệu riêng hoặc đầu ra thô vào gói công khai.

## Lineage tables after review

The paired computation uses one frozen BGE-M3 vector per distinct text. Keep the two thresholds 0.65 (cascade and ablations) and 0.75 (nearest neighbours). After any historical table or number generator, run `python analyses/lineage-audit/refresh.py analyses/lineage-audit/counts.json --apply` and repeat without `--apply` to check the TeX. See `analyses/lineage-audit/README.md` for provenance and scope. This refresh leaves census assignments unchanged.
