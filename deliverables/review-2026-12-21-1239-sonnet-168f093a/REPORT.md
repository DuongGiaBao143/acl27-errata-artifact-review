# Chấm thử ACL 2027 · From Published Corrections to Grading Decisions in NLP Benchmarks
21/12/2026 · 168F093A · 38 trang · 3 phiếu Sonnet (subagent Claude Code)

**Overall 3/2/3, P(accept) trung bình 29,3%.** Lượt Sonnet 17/12 cho 3/3/3 và 29%. R2 hạ xuống Weak reject. Cả ba phiếu cho rằng Bảng 1 đặt kết quả quan sát được cạnh kết quả giả định trên cùng một thang "gain". [R1](s1.md) · [R2](s2.md) · [R3](s3.md)

## 1. Cách chấm
- PDF chấm là bản sau khi sửa Bảng 1 và trang 18, ở worktree 648f1a03, nhánh paper/p02-cross-benchmark, HEAD a8995f1, chưa commit ([trạng thái](initial-status.txt)). Dựng lại từ bản sao nguồn ra cùng SHA-256 168F093A. Bản sạch EC406923. Cả hai có 38 trang, Limitations ở trang 9.
- Văn bản trích bằng pdftotext của MiKTeX, ra 5.403 dòng. Hồ sơ reviewer và thang điểm giống lượt Astra 21/12. Brief chỉ đổi giống lượt Sonnet 17/12: đường dẫn tuyệt đối, đọc bằng Read từng đoạn 450 dòng, chỉ dùng Read.
- Ba subagent model sonnet, mức effort mặc định, mỗi phiếu không thấy phiếu khác. Mỗi phiếu dùng 13 lần gọi công cụ, tốn 207–212 nghìn token. score.py gắn nhãn "Sonnet 5.5 high" theo mặc định cũ của script. Mức effort thực tế chưa ghi nhận được.
- Không so thẳng với Astra. Mốc so sánh là lượt Sonnet 17/12 (PDF F2563F0C).

## 2. Điểm

| Thang | R1 | R2 | R3 | TB 21/12 | Sonnet 17/12 |
|---|---:|---:|---:|---:|---:|
| Overall | 3 | 2 | 3 | 2,67 | 3,00 |
| Expertise | 4 | 3 | 3 | 3,33 | 3,33 |
| Novelty | 3 | 3 | 3 | 3,00 | 3,00 |
| Technical soundness | 4 | 3 | 4 | 3,67 | 4,00 |
| Evaluation | 3 | 3 | 3 | 3,00 | 3,00 |
| Presentation | 2 | 2 | 2 | 2,00 | 2,00 |
| Relevance | 4 | 4 | 4 | 4,00 | 4,00 |
| P(accept) | 30% | 28% | 30% | 29,3% | 29,0% |
| Major / minor | 5 / 4 | 6 / 3 | 4 / 4 | | 17 / 12 |

## 3. Nhận xét chính
- **Bảng 1 và abstract** (cả ba phiếu, MAJOR): HLE +4,80 và LoCoMo +2,83 là chính sách áp hồi cứu lên phán quyết đã lưu, các kho đó không dùng chính sách này. Hai con số này đặt cạnh mức thay khóa đo được trên Redux. Reviewer đề nghị đánh dấu giả định và tách khỏi kết quả quan sát, hoặc thu hẹp abstract về Redux.
- **Tên chưa định nghĩa** (cả ba phiếu): Feather, AlphaDiana, Inspect Evals, Gold filter xuất hiện ở trang 2 nhưng đến §6 mới giải thích.
- **R2, MAJOR**: 1,37 và 0,77 trong abstract cao hơn mọi ước lượng cân theo họ model (khoảng 0,78–1,22 và 0,54–0,73) và cao hơn panel 100 model (1,03 và 0,65). R2 đề nghị thêm phép hoán vị khóa làm mốc null.
- **Lặp lại từ các lượt trước**: chưa kiểm chứng độc lập 100 khóa, linter chưa tách AUTO/REVIEW và chưa kiểm song ngữ, census nặng nhưng không phục vụ RQ.

## 4. Đối chiếu các cờ kiểm chứng
- **Cột Max Bảng 21 trùng giữa hai panel** (R2 C2, R3 C1): không phải lỗi chép. Tính lại từ release/study/mechanisms.csv ra đúng 0,520 / 0,251 / 0,663 / 0,609 cho cả hai panel. Cực đại đến từ hai model khác nhau (falcon-180B và Bucharest-0.2) có cùng hiệu số. Có thể thêm chú thích.
- **789 dòng, 788 khớp, 2 vắng** (R3 C2): số đúng nhưng câu mơ hồ. Bản vá có 789 dòng, bản 2025 có 790 câu, 788 câu khớp. Hai câu vắng là hai câu của bản 2025.
- **MMLU-Pro "edited keys in place" trích bài gốc** (R1 C7): đúng, nên trích commit hoặc release note thay vì bài MMLU-Pro gốc.
- **Tự tham chiếu Appendix A.1** (R1 C4): nhãn app:lite là một paragraph trong A.1 nên hiện "A.1". Chỉ là chuyện trình bày.
- **Gemini 12.020 so với GPT-4o 12.032** (R2 C6), **138 lựa chọn** (R2 C5), **Evalchemy không ghim revision** (R2 C10): đúng, phần thân bài chưa giải thích.
