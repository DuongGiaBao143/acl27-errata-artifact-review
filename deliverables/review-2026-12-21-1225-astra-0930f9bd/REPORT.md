# Chấm thử ACL 2027 · From Published Corrections to Grading Decisions in NLP Benchmarks
21/12/2026 · 0930F9BD · 38 trang · 3 phiếu GPT-6.3 Astra xhigh

**3/5 ở cả ba phiếu (Weak accept), P(accept) trung bình 39,7%.** Khung "ba quyết định" chưa nâng điểm. Cả ba phiếu đều chỉ ra rằng Bảng 1 mới gộp các ước lượng khác nhau vào một cột. [R1](a1.md) · [R2](a2.md) · [R3](a3.md)

## 1. Cách chấm

- PDF chấm là bản sau khi áp bản nháp `deliverables/frame-draft-2026-12-21` vào worktree 648f1a03, nhánh paper/p02-cross-benchmark, HEAD a8995f1, chưa commit ([trạng thái](initial-status.txt)). Dựng lại từ bản sao nguồn ra cùng SHA-256 0930F9BD. Bản sạch (tùy chọn ACL final) có SHA-256 D4DCDC17. Cả hai có 38 trang, Discussion kết thúc ở trang 8, Limitations ở trang 9.
- Văn bản trích bằng pdftotext của MiKTeX, cùng bản với các lượt trước, ra 5.396 dòng. Brief giống hệt lượt 20/12, chỉ đổi số dòng.
- Mỗi phiếu chạy bằng `codex exec -s read-only` trong thư mục riêng chỉ có paper.txt và brief. Lượt 20/12 chạy theo cách khác, nhưng cùng model và mức effort. [Nhật ký](logs/) cho thấy cả ba phiếu đọc tới dòng 5.200 trở đi.
- Điểm do cùng một model chấm, theo thang mô phỏng của tác giả, với giả định 20% bài được nhận. Chênh lệch P(accept) 1–5 điểm phần trăm nằm trong mức nhiễu.

## 2. Điểm

| Thang | R1 | R2 | R3 | TB 21/12 | TB 20/12 |
|---|---:|---:|---:|---:|---:|
| Overall | 3 | 3 | 3 | 3,00 | 3,00 |
| Novelty | 3 | 3 | 3 | 3,00 | 3,00 |
| Technical soundness | 4 | 4 | 4 | 4,00 | 4,00 |
| Evaluation | 4 | 4 | 3 | 3,67 | 3,33 |
| Presentation | 4 | 4 | 4 | 4,00 | 4,00 |
| Relevance | 5 | 5 | 5 | 5,00 | 5,00 |
| P(accept) | 42% | 39% | 38% | 39,7% | 44,0% |
| Major / minor | 2 / 3 | 1 / 4 | 1 / 5 | | |

Evaluation tăng nhiều khả năng do các sửa HLE ngày 20/12, vì lượt 20/12 chấm bản FC510AFD, trước khi có các sửa đó. Bản này vì vậy khác lượt trước ở hai đợt sửa, không riêng khung mới.

## 3. Nhận xét chính

- **Bảng 1 có lỗi kiểm chứng được** (cả ba phiếu). Dòng Redux ghi "100 keys" nhưng 0,77 gồm cả 30 câu nhiều đáp án (0,61 + 0,16). Dòng MMLU-Pro nên là 0,06 (7 lượt trên 12.032 câu = 0,058), không phải 0,05 lấy từ hai điểm đã làm tròn. Dòng HLE lọc đo trên 575/2.158 câu văn bản, không phải 668/2.500. Dòng LoCoMo đo bằng cách áp bộ lọc lên ba kho khác, không phải so Feather với EverOS.
- **Major lặp lại:** R1 vẫn nêu phát hiện mạnh nhất chỉ ở một benchmark và hỏi tập cơ hội của đợt tìm ca thứ hai. R2 và R3 nêu linter chưa được kiểm chứng độc lập, chưa tách AUTO và REVIEW.
- **Khung mới:** R3 W6 cho rằng cách tách thành ba quyết định "relatively straightforward". R1 và R3 ghi nhận kết quả tìm kiếm âm là trung thực.
- **Lỗi cũ:** R2 và R3 nêu trang 18 viết các bản sao dưới ngưỡng "not in any denominator", trong khi bản 21 và 24 vẫn góp cặp vào Bảng 15.
