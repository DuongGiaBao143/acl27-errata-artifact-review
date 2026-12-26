# Chấm thử ACL 2027 · From Published Corrections to Grading Decisions in NLP Benchmarks
21/12/2026 · bản nháp cắt gọn 104FFEE8 · 40 trang · 3 phiếu Sonnet 5.5 (subagent Claude Code)

**Overall 2/3/3 (TB 2,67, không đổi). Presentation 2/2/3 (TB 2,33, trước 2,00). P(accept) TB 20,3% (trước 29,3%).** [R1](s1.md) · [R2](s2.md) · [R3](s3.md)

## 1. Cách chấm
- PDF dựng từ deliverables/trim-draft-2026-12-21/manuscript, worktree 648f1a03, HEAD a8995f1, chưa commit. Dựng lại ra cùng văn bản trích. Bản sạch đổi review sang final.
- Cùng hồ sơ, thang điểm và brief với lượt 168F093A; chỉ đổi đường dẫn, số trang (40) và số dòng (5.447). Ba subagent model sonnet, không chung ngữ cảnh. Transcript cho thấy mỗi con chỉ đọc brief và paper.txt.
- Mốc 168F093A có trước cả mốc null lẫn bản cắt gọn, nên chênh lệch không tách được tác động của riêng từng thay đổi. Ba phiếu một lượt là mẫu rất nhỏ.

## 2. Điểm

| Thang | R1 | R2 | R3 | TB | 168F093A |
|---|---:|---:|---:|---:|---:|
| Overall | 2 | 3 | 3 | 2,67 | 2,67 |
| Expertise | 4 | 3 | 4 | 3,67 | 3,33 |
| Novelty | 3 | 3 | 3 | 3,00 | 3,00 |
| Technical soundness | 4 | 3 | 3 | 3,33 | 3,67 |
| Evaluation | 3 | 3 | 3 | 3,00 | 3,00 |
| Presentation | 2 | 2 | 3 | 2,33 | 2,00 |
| Relevance | 4 | 4 | 4 | 4,00 | 4,00 |
| P(accept) | 18% | 21% | 22% | 20,3% | 29,3% |

## 3. Cờ chính
- **Một benchmark, một cặp harness, chưa thấy tác động lên so sánh thật** (cả ba, MAJOR).
- **Thân bài dày số, đọc như nhiều dự án** (cả ba): census và linter chiếm phụ lục mà không trả lời RQ; thân bài nêu 129 bản sao nhưng không nêu kết quả.
- **Bảng 1 đặt cạnh nhau số không so được** (R1 W4, R2 W2): tập câu, panel, mẫu số khác nhau, không có n. R2 đòi mốc đối chiếu cho phép lọc (bỏ ngẫu nhiên cùng số câu theo môn).
- **Mốc null khóa** (R1 W6, R2 W3, R3 W5): chỉ cho thấy model trùng khóa đề xuất, không trả lời RQ, không nên ở abstract; nên hoán vị trong cùng môn.
- **Linter** (R1 W8, R3 W3): thua phép join theo ID, ngưỡng 0,62 vượt ngân sách lỗi, `--fix` ghi cả REVIEW.
- **Gema et al.** (R1 W5): bài chưa nói mình thêm gì so với thay đổi điểm mà bài Redux đã báo. Đã xem abstract arXiv 2406.04127: có nêu chênh lệch điểm đáng kể; chưa đọc bảng.

## 4. Đối chiếu cờ kiểm chứng
| Cờ | Kết quả đối chiếu |
|---|---|
| "Keep 575 verified" mơ hồ (R1 C2, R3 C3) | Đúng; chữ này thêm ở lượt sửa cuối. Đổi thành Gold và giải thích trong chú thích. |
| "(+1.03, +0.65)" không nhãn (cả ba) | Đúng. |
| 0,77 gồm 149 lượt do fallback (R1 C1, R2 C1) | Đúng; §5.2 đã nêu 0,73, abstract chưa. |
| Câu BBH "matching content" (R3 C1) | Câu có thật; lý do loại là khác ở việc đếm câu, không phải ở đáp án. Nên viết rõ. |
| "14 originals or corrections" so với Table 8 (R2 C3) | Chưa đối chiếu được đơn vị. |
| 9.618 patch records, "optional linter policies", "lineage frame" (R3 C2/C5, R1 C5) | Chưa sửa; hai cụm sau có thật trong nguồn. |
| Đoạn Ethics về rating forms gây lo (R1 W9) | Là nội dung đạo đức; để tác giả quyết. |

## 5. Việc làm được
- Chỉ sửa chữ: Gold thay verified; dán nhãn cặp số và nói cách chọn 100 model; abstract ghi "EvalScope's answers" hoặc kèm 0,73; làm rõ câu BBH.
- Tính thêm từ dữ liệu có sẵn (post hoc): mốc bỏ câu ngẫu nhiên theo môn cho phép lọc; hoán vị khóa trong cùng môn.
- Cần đọc thêm: bảng điểm của Gema et al. để nêu phần mới.
- Sửa chữ không giải quyết được: benchmark thứ hai, người kiểm khóa, chạy end-to-end.
