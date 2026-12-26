# Chấm lại P05-ERRATA · 17/12/2026 (lượt sonnet, cùng PDF F2563F0C)

Bản chấm: PDF F2563F0C (36 trang, thân bài 8, Limitations trang 9), trùng từng byte với lượt Astra 16:26. HEAD 2798507, nhánh main.
Đính chính 19/12/2026: khôi phục ba phiếu gốc và sửa các kết luận sai của người tổng hợp, xem mục 11. Điểm không đổi.
Kết luận nhanh: **3,00 / 5 (Weak accept), P(accept) 29%.** Ba phiếu cùng Overall 3, không ai bảo vệ bài (không phiếu ≥ 4), không ai phản đối mạnh. Vùng ranh giới theo mục 9.3.

## 1. Cách chấm
- Model: subagent `sonnet` (Claude), theo `{MODEL}` mặc định của hướng dẫn. Lượt trước dùng `gpt-6.3-astra` xhigh, nên **điểm hai lượt không so thẳng được** (chỉ cùng PDF, brief, hồ sơ R1/R2/R3).
- Brief: lấy từ lượt Astra, chỉ đổi cách đọc (Read, đoạn 450 dòng) và đường dẫn. Cùng `paper.txt` (SHA c76bf2cf…, 4.874 dòng, khớp lượt trước). Không có lane C nên dùng Agent tool, token tính vào quota hiện tại.
- Mỗi reviewer đọc riêng, không thấy phiếu khác. Nhật ký cho thấy cả ba chỉ dùng công cụ Read, chỉ mở brief của mình và `paper.txt`, và đã nhận đủ 4.874 dòng. Số lần Read là 12, 12 và 20.
- Phiếu gốc: [R1](s1.md) · [R2](s2.md) · [R3](s3.md). Khôi phục nguyên văn ngày 19/12 từ bản bàn giao trong nhật ký phiên `5006f7ba-9b53-4f39-a32d-2c3d09195588`, chỉ chuẩn hóa dòng trống cuối tệp.
- Chưa ghi nhận chi phí. Người tổng hợp chưa tự đọc toàn bài (bước 6 của quy trình), chỉ đối chiếu các cờ và những đoạn liên quan.

## 2. Điểm từng reviewer
| Thang | R1 · Đánh giá NLP | R2 · Thống kê | R3 · Hạ tầng đa ngôn ngữ |
|---|---:|---:|---:|
| Overall | 3 | 3 | 3 |
| Expertise /4 | 3 | 4 | 3 |
| Novelty | 3 | 3 | 3 |
| Technical soundness | 4 | 4 | 4 |
| Evaluation | 3 | 3 | 3 |
| Presentation | 2 | 2 | 2 |
| Relevance | 4 | 4 | 4 |
| P(accept) | 27% | 30% | 30% |
| Major / minor | 6 / 3 | 6 / 5 | 5 / 4 |

## 3. Tổng hợp
| Thang | Sonnet (lượt này) | Astra 16:26 | Chênh |
|---|---:|---:|---:|
| Overall | 3,00 | 3,00 | 0 |
| Overall theo expertise | 3,00 | 3,00 | 0 |
| Novelty | 3,00 | 3,00 | 0 |
| Technical soundness | 4,00 | 4,00 | 0 |
| Evaluation | 3,00 | 4,00 | −1,00 |
| Presentation | 2,00 | 4,00 | −2,00 |
| Relevance | 4,00 | 5,00 | −1,00 |
| P(accept) | 29,0% | 44,3% | −15,3 điểm % |
| Độ lệch Overall | 0 | 0 | 0 |
| Người bảo vệ bài | 0 | 0 | 0 |

Overall và Technical soundness ổn định qua hai model. Sonnet khắt khe hơn rõ ở Presentation, Evaluation và P(accept): PDF không đổi nên đây không phải dấu hiệu bài xấu đi. Model, cách gọi và độ ngẫu nhiên giữa các lượt đều có thể góp phần, và chưa tách được.

## 4. Điểm mạnh chung (cả ba phiếu)
- Thăm dò grader bằng đủ bốn chữ A–D, cho thấy cùng một tệp nhưng khác điểm (66.920 phán quyết).
- Giữ nguyên dự đoán, tách chọn câu khỏi chấp nhận đáp án, phân rã được/mất điểm, độ nhạy kỹ.
- Công bố giới hạn và lịch sử phân tích rõ. Bộ tái lập nhiều tầng. Số liệu các phiếu tự kiểm đều khớp.

## 5. Điểm yếu chung
| # | Điểm yếu | Mức | Ai nêu |
|---|---|---|---|
| 1 | Khóa thay thế chưa được người xác thực độc lập, hiệu ứng nhỏ (+0,77; 8/2.346 cặp đảo hạng), chưa chứng minh đổi kết luận | MAJOR | R1, R2, R3 |
| 2 | Không có khoảng bất định (bootstrap theo câu hoặc cụm), số cặp đảo hạng mong manh theo cách xử lý hòa | MAJOR (R2), trong W2 (R1), MINOR (R3) | R1, R2, R3 |
| 3 | Census, linter, lineage: lỏng gắn với RQ, phụ thuộc Hub top-60, ngày tạo làm proxy, false-link vượt ngân sách 5% | MAJOR | R1, R2, R3 |
| 4 | LoCoMo gần như số học: loại câu khó thì điểm tăng; 10 cấu hình không độc lập; thiếu đối chứng judge lặp | MAJOR | R1, R2, R3 |
| 5 | Lượt sinh bảy checkpoint chỉ mang tính thăm dò, chọn và thử lại sau khi quan sát | MAJOR (R1), MINOR (R2) | R1, R2 |
| 6 | Trình bày dày, định nghĩa nằm ở phụ lục (errata-lint, Built/Other, Feather/EverOS/Narva…) | MAJOR (R1, R3), MINOR (R2) | R1, R2, R3 |
| 7 | Abstract nêu +0,77 mà không tách thay khóa đơn (+0,61) khỏi nới nhiều đáp án (+0,16). Phần nới gồm 149 lượt do fallback, bỏ đi còn +0,73. Lỗi tách chỉ mục của EvalScope 1.9.0 **không** nằm trong +0,77 (xem 8.3) | MAJOR | R2 |
| 8 | Phụ thuộc virology: 1.397/3.004 lượt ròng (46,5%) của panel 69, riêng khóa đơn còn +0,29 khi bỏ môn này | MAJOR | R2 |
| 9 | Ngưỡng CLI 0,62 khác ngưỡng census 0,65; abstention chỉ kiểm bằng xóa ngẫu nhiên 20% | MAJOR | R3 |
| 10 | Thiếu bằng chứng ngoài Redux cho RQ1 (một họ benchmark) | MAJOR | R3 |

## 6. Câu hỏi gộp (đổi được điểm)
1. Khoảng bất định theo câu hoặc cụm cho +0,77, +1,37 và số cặp đảo hạng; kết luận nào của người dùng thực sự đổi?
2. Có xác thực người (dù mẫu nhỏ) cho 100 khóa thay thế và các sửa đổi dịch không?
3. Hiệu ứng phân rã theo môn: bao nhiêu trong 100 thay thế và 30 đa đáp án thuộc virology và luật?
4. Vì sao abstract nêu +0,77 thay vì +0,61 (khóa đơn) hoặc +0,73 (bỏ fallback)?
5. LoCoMo: chạy lại judge với tham chiếu gốc để tách nhiễu judge khỏi đổi tham chiếu.
6. Với 52 bản sao sau mốc tham chiếu, bao nhiêu bản từng được harness nạp? Ngân sách 5% đặt khi nào?

## 7. Việc giúp tăng điểm (gộp)
- Bootstrap theo câu và cụm cho mọi số chính; đưa kết quả khóa đơn lên abstract.
- Xác thực độc lập một mẫu khóa và bản vá dịch, tính lại hiệu ứng trên phần đã xác thực.
- Chuyển census, linter xuống vai phụ, đưa định nghĩa và bằng chứng RQ1/RQ2 lên thân bài; thêm một benchmark thứ hai có thăm dò native grader.

## 8. Lỗi kiểm được (đã đối chiếu nguồn)
### 8.1 Xác nhận
| # | Trang | Lỗi | Ai nêu | File |
|---|---|---|---|---|
| 1 | 8 | Nhãn "Filter" trong mẫu báo cáo chỉ việc loại 21 câu viết lại, còn §5 dùng "Filter" cho phép lọc 5.700 → 5.330. Lỗi đặt nhãn, không ảnh hưởng số liệu | R3-#1 | `manuscript/sections/08_discussion.tex:13`, `06_results.tex:75` |

### 8.2 Hợp lý
| Mục | Nhận xét |
|---|---|
| errata-lint nêu ở trang 1 nhưng hầu như không được mô tả trong thân bài (R1-C5, R2-C4, R3-#3) | Thân bài chỉ nhắc thêm ở §7 và dẫn tới phụ lục. Nên thêm một câu mô tả |
| Tên hệ thống ở §6.3 (R1-C4, R3-#2) | Đúng một phần. Feather và EverOS đã được mô tả và có liên kết. Narva, Memanto và Caura chỉ được gọi là kho lưu trữ công khai, chi tiết ở B.2 |
| TruthfulQA 789, 788 và 2 (R1-C3) | 788 + 2 = 790 là số câu của bản 2025, còn 789 là số hàng của bản Hub. Số khớp, câu văn dễ hiểu nhầm |
| +3.004 và +3.033 (R3-#4) | Câu liền trước đã ghi commit audit. Có thể nói rõ hơn vì sao 1.9.0 khác |
| Ngưỡng 0,62 so với 0,65 (R3-#5) | Đúng là hai mốc khác nhau. Bảng 18 đánh giá cả hai, nên không đúng khi nói mặc định chưa được đánh giá |
| "frozen τ" ở A.1 (R2-C5) | Giá trị chỉ có ở B.6 và phụ lục C. Nên ghi 0,65 tại chỗ |
| Ngân sách 5% (R2-C6) | Bài công bố false-link 6,4–10,0% vượt 5%. Chưa tìm được thời điểm đặt ngân sách, nên chưa kết luận là đặt sau khi có kết quả |

### 8.3 Loại
| Mục | Vì sao loại |
|---|---|
| Bảng 16, cột Max trùng ở hai khối bỏ virology (R1-C2, R2-C1) | Trùng hợp thật. Tính lại từ `release/study/mechanisms.csv`: hai panel không chung model, cùng có mức cực đại 29, 14, 37 và 34 câu trên 5.582. Ví dụ ở dòng Both là falcon-180B và Marcoro14-7B-slerp |
| +0,77 chứa lỗi tách chỉ mục của EvalScope 1.9.0 (R2-W2) | +0,77 tính từ commit audit `fb61a8dd` (ròng 3.004). 29 lượt thêm chỉ thuộc bản 1.9.0 (ròng 3.033) |
| "Byte-identical" (R1-C1, R2-C3) | Câu ở trang 1 đã giới hạn "In our audit". Phụ lục A ghi mọi tệp môn khớp bản Hugging Face theo SHA-256. Bài không khẳng định điều này cho các lượt công khai |
| Cột Bảng 7 chưa định nghĩa (R2-C7, R3-#7) | Chú thích Bảng 7 ở trang 6 định nghĩa các cột |
| Hash `fb61a8dd` và `fb61a8d` (R3-#6) | Cùng commit, chỉ khác độ dài tiền tố |

## 9. So với lượt Astra 16:26
Overall, Novelty và Technical soundness trùng khớp. Phần chênh (Presentation −2, Evaluation −1) cùng chiều với hai điểm yếu Astra đã nêu: bằng chứng ngoài Redux và linter dịch. Sonnet nhấn thêm ba điều mới: thiếu khoảng bất định, abstract chưa tách +0,61 khỏi +0,77, và thân bài phụ thuộc phụ lục. Cờ cũ về LoCoMo và lượt Redux công khai vẫn còn.

## 10. Gợi ý cho bản sửa
| Phê bình | Việc cần làm |
|---|---|
| Không có khoảng bất định | Bootstrap theo câu và môn cho 0,77 / 1,37 / số đảo hạng; có sẵn dự đoán cố định nên rẻ |
| Abstract chưa tách hai cơ chế | Nêu +0,61 cạnh +0,77. Bảng 4 đã có +0,61, Bảng 16 có mức bỏ virology +0,29 |
| Bảng 16 Max trùng | Không cần sửa số. Có thể thêm một câu rằng hai panel không chung model |
| Định nghĩa muộn | Thêm câu mô tả errata-lint và ba kho Narva, Memanto, Caura ở thân bài. Đổi nhãn "Filter" trong mẫu báo cáo |
| Không xác thực người | Chưa có nguồn; giữ giới hạn, không dùng phiếu chưa xác minh |

## 11. Đính chính 19/12/2026
- Bảng 16 bị xếp nhầm vào "Xác nhận". Đã chuyển sang "Loại" sau khi tính lại từ dữ liệu theo model.
- Đã bỏ khẳng định rằng +0,77 lẫn lỗi của EvalScope 1.9.0.
- R1 có 6 major và 3 minor, bản cũ ghi 5 và 4.
- Các cờ "byte-identical" và Bảng 7 chuyển sang "Loại". Cờ "Filter" chuyển sang "Xác nhận".
- Bản cũ nói phiếu gốc nằm trong `transcript-r1..r3.jsonl`, nhưng ba tệp đó rỗng và `s1..s3.md` chỉ ghi "MISSING". Đã khôi phục `s1..s3.md` và bỏ ba tệp rỗng.

## Phụ lục: tệp
`s1..s3.md`, `brief-r1..r3.txt` và `paper.txt` trong cùng thư mục. Đường dẫn trong brief là tên thư mục lúc chạy. Lượt Astra: `../review-2026-12-17-1626-astra-f2563f0c/`.
