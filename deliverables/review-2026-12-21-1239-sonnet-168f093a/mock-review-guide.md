# Hướng dẫn chấm thử bài báo như giám khảo hội nghị

File này dùng chung cho mọi bài báo và mọi hội nghị. Có ba loại nội dung:

- **Ô cần điền** có dạng `{TÊN_Ô}`. Điền một lần ở mục 1, rồi dùng lại ở brief (mục 6) và báo cáo (mục 10).
- **Mặc định chỉnh được**, đánh dấu ✎: dùng luôn được, nhưng nên sửa cho hợp hội nghị hoặc bài đang chấm.
- **Quy tắc cố định**: phần giữ cho các lượt chấm so sánh được với nhau. Chỉ đổi khi chấp nhận rằng điểm mới không còn so được với điểm cũ.

Sửa gì thì ghi vào **Nhật ký điều chỉnh** ở cuối file, để các lượt sau biết điểm được chấm theo luật nào.

---

## 1. Cấu hình

| Ô | Nghĩa | Ví dụ |
|---|---|---|
| `{VENUE}` | Tên đầy đủ của hội nghị | ACM MobiSys 2027 |
| `{VENUE_SHORT}` | Tên ngắn | MobiSys |
| `{TITLE}` | Tiêu đề bài | |
| `{BLIND_MODE}` | double blind hay single blind | double blind |
| `{ACCEPT_RATE}` ✎ | Tỷ lệ nhận bài gần đúng của hội nghị | 20% |
| `{BODY_PAGES}` | Giới hạn thân bài | 12 |
| `{N_PAGES}` | Tổng số trang của PDF | 23 |
| `{LAYOUT_NOTE}` | Mô tả cấu trúc PDF cho giám khảo | the body is pages 1 to 12, then References, then Appendix A and B |
| `{TEXT_FILE}` | Tên file chữ đã trích | paper.txt |
| `{N_LINES}`, `{CHUNK}` | Số dòng của file chữ; số dòng mỗi lần đọc | 2.275; 450 |
| `{N_REVIEWERS}` ✎ | Số giám khảo | 3 |
| `{MODEL}` ✎ | Model chạy giám khảo | sonnet |
| `{TOOLS}` ✎ | Công cụ giám khảo được dùng | Read |
| `{CRITERIA_LIST}` ✎ | Tiêu chí của hội nghị (mục 3) | novelty and significance for mobile systems; technical soundness; ... |
| `{CHAMPION_MIN}` ✎ | Điểm Overall tối thiểu để tính là người bảo vệ bài | 4 |
| `{INCLUDE_INTERNAL}` ✎ | Có gộp điểm của người chấm nội bộ (người biết bối cảnh dự án) vào trung bình không | không |
| `{PREV_ROUND}` | Lượt chấm trước để so sánh (ngày, commit, thư mục) | 19/11, 9fdc7b2, lanec-review |

---

## 2. Quy trình

| Bước | Việc | Ghi chú |
|---|---|---|
| 1 | **Chốt bản chấm.** Ghi rõ commit hoặc phiên bản PDF | Chấm đúng bản sẽ nộp, không chấm bản nháp |
| 2 | **Làm sạch PDF.** Bản ở chế độ review có số dòng ở lề thì build lại từ cùng mã nguồn, bỏ tùy chọn review (với acmart: bỏ `review` trong `\documentclass`). Kiểm lại số trang và vị trí Conclusion, References | Số dòng làm bẩn chữ trích ra |
| 3 | **Trích chữ** từng trang, mỗi trang có mốc `===== PDF page N of {N_PAGES} =====` | Bố cục hai cột: `pdftotext` từng trang cho thứ tự đọc tốt hơn markitdown. Phải nói rõ với người dùng nếu không dùng markitdown |
| 4 | **Chọn hồ sơ giám khảo** (mục 5) và **điền brief** (mục 6) | Các giám khảo dùng chung một brief, chỉ khác phần `{PROFILE}` |
| 5 | **Chạy giám khảo độc lập và song song.** Mỗi giám khảo một tiến trình riêng, không ai thấy bài của người khác | Nhiệt độ, model, brief giữ nguyên giữa các lượt nếu muốn so sánh |
| 6 | **Tự đọc toàn bài** (người tổng hợp), ghi các chỗ nghi sai | Để có góc nhìn riêng, và để kiểm cờ của giám khảo |
| 7 | **Kiểm từng cờ** theo mục 8, xếp vào Xác nhận, Hợp lý hoặc Loại | Không chuyển cờ của giám khảo cho người dùng khi chưa kiểm |
| 8 | **Tổng hợp điểm** theo mục 9 | |
| 9 | **So với lượt trước**: điểm, lỗi nào đã sửa, lỗi nào còn | Chỉ so được khi brief, model, hồ sơ giống nhau |
| 10 | **Viết báo cáo** theo mẫu ở mục 10 | |

---

## 3. Tiêu chí chấm ✎

Mặc định theo các hội nghị hệ thống (MobiSys, MobiCom, SenSys, NSDI...). Đổi theo call for papers của hội nghị đang nhắm.

1. Độ mới và tầm quan trọng với lĩnh vực của hội nghị.
2. Độ chắc về kỹ thuật (lý thuyết và hệ thống).
3. Chất lượng và độ thực tế của đánh giá: thiết bị hoặc dữ liệu thật, workload, baseline, thống kê.
4. Tính thực tế và chi phí vận hành.
5. Độ rõ ràng của trình bày.
6. Khả năng tái lập (artifact, mã, dữ liệu).

Chuỗi `{CRITERIA_LIST}` mặc định: `novelty and significance for {FIELD}; technical soundness (theory and system); quality and realism of the evaluation (real devices, workloads, baselines, statistical rigor); practicality and overhead; clarity of presentation; reproducibility`.

---

## 4. Thang đo

### 4.1 Overall merit (1 đến 5) ✎

| Điểm | Nhãn | Nghĩa |
|---|---|---|
| 1 | Reject | Lỗi nghiêm trọng hoặc đóng góp không đủ |
| 2 | Weak reject | Có giá trị nhưng điểm yếu lớn; sẽ không đứng ra bảo vệ |
| 3 | Weak accept | Có thể nhận; sẽ không phản đối |
| 4 | Accept | Nên nhận; sẵn sàng bảo vệ bài trong thảo luận PC |
| 5 | Strong accept | Bài xuất sắc của hội nghị |

Hội nghị dùng thang khác (1 đến 4, hoặc 1 đến 6 có thêm "Major revision") thì thay bảng này, sửa phần OUTPUT của brief, và sửa dải quyết định ở mục 9.3 cho khớp.

### 4.2 Reviewer expertise (1 đến 4)

1 Không quen lĩnh vực, 2 Biết sơ, 3 Am hiểu, 4 Chuyên gia.

### 4.3 Các thang phụ (1 đến 5) ✎

| Điểm | Novelty | Technical soundness | Evaluation | Presentation | Relevance |
|---|---|---|---|---|---|
| 1 | Đã biết | Sai nặng | Không có hoặc không dùng được | Không đọc nổi | Lạc đề |
| 2 | Khác ít so với công trình đã có | Nhiều khẳng định quan trọng thiếu căn cứ | Yếu: chủ yếu mô phỏng, cỡ mẫu nhỏ, baseline lệch | Khó theo dõi, nhiều chỗ sai | Liên quan ít |
| 3 | Cách đặt vấn đề hoặc cách ghép mới, kỹ thuật mới vừa phải | Phần lớn chắc, còn lỗ hổng hoặc giả định chưa kiểm | Đủ đỡ các khẳng định chính, có giới hạn | Đọc được, còn lỗi | Liên quan |
| 4 | Ý tưởng hoặc kỹ thuật mới rõ ràng | Chắc, lỗi nhỏ | Kỹ: dữ liệu hoặc thiết bị thật, baseline mạnh | Rõ ràng | Đúng mảng của hội nghị |
| 5 | Mở hướng mới | Chặt chẽ | Mẫu mực | Xuất sắc | Cốt lõi của hội nghị |

Bảng mô tả này dùng để người tổng hợp đọc điểm cho thống nhất. Muốn giám khảo chấm sát mô tả hơn thì dán bảng vào brief, ngay sau dòng `Judge against ...`. Khi đã dán thì lượt sau cũng phải dán, nếu không điểm không so được.

### 4.4 P(accept) (0 đến 1)

Xác suất giám khảo ước tính bài được nhận sau thảo luận PC. Thang này cho thấy giám khảo "nghiêng" về phía nào, kể cả khi hai bài cùng Overall 2.

---

## 5. Hồ sơ giám khảo ✎

Chọn `{N_REVIEWERS}` góc nhìn mà một PC thật hay phân cho bài. Ba góc mặc định:

| Mã | Góc nhìn | Khung hồ sơ (điền phần trong ngoặc nhọn) |
|---|---|---|
| D | **Chuyên gia đúng mảng** của bài, publish ở chính hội nghị này | `Reviewer A, {domain} expert. You publish at {venues} on {topics}. You care whether the problem is real in practice, whether the testbed and workloads are realistic, whether results generalize beyond {narrow setting}, and whether the system is deployable ({deployment concerns}).` |
| M | **Chuyên gia phương pháp** mà bài dựa vào (lý thuyết, thống kê, học máy, hệ phân tán...) | `Reviewer B, {method} expert with a background in {theory}. You check whether the model and theorems are correct and new relative to classical results ({classics}), whether the guarantees hold under the stated assumptions, and whether an evaluation that simulates the authors' own model is circular.` |
| U | **Người ở mảng lân cận** hoặc người sẽ dùng kết quả | `Reviewer C, researcher on {adjacent area} ({named systems or benchmarks}). You judge whether the {key study} is convincing (sample sizes, model choice, number of {units}, baselines), whether this problem matters in practice today, and whether the comparison against {baselines} is fair.` |

Mở rộng tùy chọn: thêm giám khảo **S** khó tính về thực nghiệm và tái lập, hoặc thay U bằng góc nhìn công nghiệp. Nhiều hơn 4 giám khảo thường chỉ lặp lại ý.

Nguyên tắc chọn hồ sơ:

- Mỗi hồ sơ nêu rõ **họ quan tâm điều gì**: đó là thứ quyết định họ soi phần nào.
- Có ít nhất một hồ sơ sẽ soi đúng điểm yếu mà nhóm đang lo nhất.
- Không viết hồ sơ theo hướng "thân thiện với bài".
- Giữ nguyên hồ sơ giữa các lượt chấm của cùng một bài.

---

## 6. Brief mẫu

Phần chung giữ nguyên cho mọi giám khảo; chỉ thay `{PROFILE}`. Giám khảo viết review bằng tiếng Anh như hội nghị thật; đổi ngôn ngữ ở dòng `in English` nếu cần.

```text
You are a reviewer on the {VENUE} technical program committee, writing a round-one review of the submission "{TITLE}". The review is {BLIND_MODE}.

The full paper text is in {TEXT_FILE} in the current folder. It was extracted from the submitted PDF ({N_PAGES} pages): {LAYOUT_NOTE} (the body limit is {BODY_PAGES} pages). Page markers look like "===== PDF page N of {N_PAGES} =====". Tables appear as extracted text. Figures are NOT visible to you: you only see their captions and any text inside them. Do not praise or penalize figure quality; say so where it matters.

Read the whole file before writing. It is about {N_LINES} lines: call Read with offset and limit in chunks of {CHUNK} lines until you reach the end. {VENUE_SHORT} reviewers are not required to read the appendix, but you may use it to check claims made in the body.

YOUR PROFILE
{PROFILE}

CALIBRATION
{VENUE_SHORT} accepts roughly {ACCEPT_RATE} of submissions, and most submissions get Weak reject or Reject in round one. Review as a careful, skeptical but fair PC member. Anchor every weakness to a section and page. Do not invent content that is not in the paper. Do not soften scores to be polite. If something is unclear rather than wrong, say it is unclear.

Judge against {VENUE_SHORT} criteria: {CRITERIA_LIST}.

OUTPUT
Return the review in exactly this format, in English, with no preamble and nothing after it:

OVERALL_MERIT: <1 to 5> (1 Reject, 2 Weak reject, 3 Weak accept, 4 Accept, 5 Strong accept)
REVIEWER_EXPERTISE: <1 to 4> (1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert)
NOVELTY: <1 to 5>
TECHNICAL_SOUNDNESS: <1 to 5>
EVALUATION: <1 to 5>
PRESENTATION: <1 to 5>
RELEVANCE_TO_{VENUE_SHORT}: <1 to 5>
P_ACCEPT: <your probability, 0 to 1, that this paper is accepted after PC discussion>

## Paper summary
3 to 5 sentences.

## Strengths
- S1 ...

## Weaknesses
- W1 [MAJOR or MINOR] (section, page N) ...

## Questions for the authors
At most 5, numbered. Only questions whose answers could change your score.

## What would raise your score
At most 3 bullets.

## Checkable issues
A Markdown table with columns: ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem. List only concrete, verifiable problems: numbers that contradict each other, claims the cited table or section does not support, terms used before they are defined, numbers that do not add up. Write "none" if there are none.

Do not modify any file. Use no tool other than {TOOLS}.
```

---

## 7. Định dạng review

Mỗi bản review phải có đủ: 7 thang điểm và P(accept); tóm tắt 3 đến 5 câu; điểm mạnh; điểm yếu gắn nhãn MAJOR hoặc MINOR kèm mục và trang; tối đa 5 câu hỏi có thể đổi điểm; tối đa 3 việc giúp tăng điểm; bảng lỗi kiểm được. Bản nào thiếu thì chạy lại giám khảo đó, không tự điền thay.

---

## 8. Kiểm cờ

### 8.1 Ba loại kết luận

| Loại | Khi nào |
|---|---|
| **Xác nhận** | Đã đối chiếu với mã nguồn, bảng, CSV hoặc số liệu gốc và thấy đúng là lỗi. Ghi rõ nguyên nhân và file chứa lỗi |
| **Hợp lý** | Ý đúng nhưng không phải lỗi số liệu: chỗ mơ hồ, thiếu giải thích, giả định nên nói rõ |
| **Loại** | Cờ sai. Ghi lý do loại |

### 8.2 Cách kiểm

1. Tìm câu bị trích trong mã nguồn (`.tex` hoặc file nguồn tương đương), không chỉ trong chữ trích từ PDF.
2. Số liệu sinh tự động thì lần theo macro tới script và CSV gốc.
3. Hai con số "mâu thuẫn" thì kiểm xem chúng có thuộc cùng một cấu hình thí nghiệm không.
4. Cờ "dùng trước khi định nghĩa" thì tìm cả trong chú thích hình, chú thích bảng và footnote.
5. Một cờ được nhiều giám khảo cùng nêu vẫn phải kiểm như cờ của một người.

### 8.3 Cờ sai hay gặp khi giám khảo chỉ đọc chữ trích

- Ký hiệu toán bị dời chỗ: dấu căn, chỉ số trên và dưới, phân số. Ví dụ: dấu căn của một vế nhảy sang vế khác.
- Bảng bị trộn cột hoặc trộn hàng, nhất là bảng nhiều cấp.
- Chữ trong hình bị lẫn vào đoạn văn.
- Từ bị ngắt dòng có gạch nối ("noth- ing").
- Hai thế giới mô phỏng hoặc hai cấu hình khác nhau bị coi là một.
- Nhận xét về hình, trong khi giám khảo không xem được hình.

---

## 9. Tổng hợp điểm

### 9.1 Công thức

Với giám khảo i (i từ 1 đến n), thang k, điểm s_ik, expertise e_i:

| Chỉ số | Công thức |
|---|---|
| Trung bình thang k | (s_1k + s_2k + ... + s_nk) / n |
| Overall theo trọng số expertise | (e_1·s_1 + ... + e_n·s_n) / (e_1 + ... + e_n), với s_i là Overall |
| Độ lệch Overall | max(s_i) trừ min(s_i) |
| Số người bảo vệ bài | số giám khảo có Overall ≥ `{CHAMPION_MIN}` |
| Số người phản đối mạnh | số giám khảo có Overall = 1 |
| P(accept) | trung bình của n giám khảo |
| Thay đổi so với lượt trước | trung bình lượt này trừ trung bình lượt trước, theo từng thang |

Điểm của người chấm nội bộ: theo `{INCLUDE_INTERNAL}`. Mặc định báo riêng, không gộp, vì người đó biết bối cảnh dự án nên không độc lập.

### 9.2 Đọc độ lệch

- Độ lệch 0 hoặc 1: giám khảo đồng thuận, kết quả đáng tin hơn.
- Độ lệch từ 2 trở lên: đọc kỹ lý do của người cao nhất và người thấp nhất. PC thật sẽ thảo luận đúng chỗ này.

### 9.3 Dải quyết định ✎

Heuristic, không phải quy định chính thức của hội nghị nào:

| Trung bình Overall | Đọc là |
|---|---|
| từ 3,5 trở lên, có ít nhất một người bảo vệ bài | Nhiều khả năng được nhận |
| từ 2,5 đến dưới 3,5 | Vùng ranh giới, phụ thuộc thảo luận PC và rebuttal |
| dưới 2,5 | Nhiều khả năng bị loại ở vòng 1 |

Thêm điều kiện: không có người bảo vệ bài thì hạ một bậc, dù trung bình cao.

### 9.4 Giới hạn của chấm thử

- Giám khảo LLM hay cho điểm sát nhau và sát mức hiệu chỉnh trong brief, nên điểm tuyệt đối không phải là dự đoán. Giá trị chính là **so giữa các lượt** (cùng brief, model, hồ sơ) và **danh sách điểm yếu, lỗi kiểm được**.
- Giám khảo không xem hình. Bài dựa nhiều vào hình thì điểm Presentation kém tin cậy.
- Chữ trích từ PDF có lỗi (mục 8.3); không trừ điểm bài vì lỗi trích.

---

## 10. Mẫu báo cáo

```markdown
# Chấm thử {TITLE ngắn} theo chuẩn {VENUE} ({ngày})

Bản chấm: {commit hoặc phiên bản}, PDF {N_PAGES} trang.
Kết luận nhanh: **{trung bình Overall} / 5 ({nhãn}), P(accept) {trung bình}.** {một câu về đồng thuận và người bảo vệ bài}

## 1. Cách chấm
{quy trình đã chạy, model, công cụ, cách trích chữ, chi phí; ghi mọi chỗ lệch so với hướng dẫn}

## 2. Điểm từng giám khảo
| Thang | R1 ({góc nhìn}) | R2 | R3 |
|---|---|---|---|
| Overall merit | | | |
| Expertise | | | |
| Novelty | | | |
| Technical soundness | | | |
| Evaluation | | | |
| Presentation | | | |
| Relevance | | | |
| P(accept) | | | |

## 3. Điểm tổng hợp cuối
| Thang | Trung bình lượt này | Lượt trước | Thay đổi |
|---|---|---|---|
| Overall merit | | | |
| Overall theo trọng số expertise | | | |
| ... | | | |
| P(accept) | | | |
| Độ lệch Overall | | | |
| Số người bảo vệ bài | | | |
**Kết luận:** {dải quyết định ở mục 9.3 và lý do}

## 4. Điểm mạnh chung
| Điểm mạnh | Ai nêu |

## 5. Điểm yếu chung
| # | Điểm yếu | Mức | Ai nêu |

## 6. Câu hỏi cho tác giả (gộp, bỏ trùng)
## 7. Việc giúp tăng điểm (gộp)

## 8. Lỗi kiểm được
### 8.1 Xác nhận
| # | Trang | Lỗi | Ai nêu | File |
### 8.2 Hợp lý
| Mục | Nhận xét |
### 8.3 Loại
| Mục | Vì sao loại |

## 9. So với lượt trước
| Lỗi đã xác nhận ở lượt trước | Trạng thái lượt này |

## 10. Gợi ý cho rebuttal hoặc bản sửa
| Phê bình | Bằng chứng có sẵn hoặc việc cần làm |

## Phụ lục: tệp gốc
{đường dẫn các bản review nguyên văn, brief, file chữ, JSON kết quả}
```

---

## 11. Chạy giám khảo trên máy này ✎

Đây là phần riêng của máy, sửa khi đổi máy hoặc đổi tài khoản.

- Giám khảo chạy ở **lane C** (config dir `~/.claude-c`, tài khoản riêng), không trừ quota của lane A. Một giám khảo một lệnh, chạy nền, các giám khảo song song:

```bash
cd "<thư mục chứa {TEXT_FILE} và brief>"
for r in 1 2 3; do
  (CLAUDE_CONFIG_DIR="$HOME/.claude-c" claude -p "$(cat brief-r$r.txt)" \
     --model {MODEL} --allowedTools "{TOOLS}" --output-format json > out-r$r.json 2> err-r$r.txt) &
done; wait
```

- Chỉ đọc trường `result` trong JSON; trường `total_cost_usd` cho biết chi phí. Mỗi giám khảo đọc khoảng 2.000 dòng tốn chừng 0,7 USD.
- Lane C là tài khoản của tổ chức khác. Trước khi gửi bản thảo chưa công bố sang đó, phải chắc là được phép.
- Không có lane C thì dùng subagent (Agent tool) với cùng brief, nhưng khi đó token tính vào quota hiện tại.

---

## Nhật ký điều chỉnh

| Ngày | Điều chỉnh | Lý do | Ảnh hưởng tới so sánh |
|---|---|---|---|
| 21/11/2026 | Tạo file từ hai lượt chấm thử bài GhostEffect (19/11 và 21/11) | Dùng chung cho các bài sau | Không |
| | | | |
