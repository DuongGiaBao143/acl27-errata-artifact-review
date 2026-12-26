# PLAN-TO-4 · ERRATA · 16/12/2026

**Cập nhật 17/12.** Bản trên nhánh paper/p02-cross-benchmark đã tích hợp P1.1 và P1.2. P0.1 có [bảy checkpoint](release/SAMPLED.md) theo quy trình nhiều lượt, chưa cô lập bước trích giữa các harness. P0.2 có hai đối chiếu ngoài MMLU, chưa lặp lại cơ chế hai trường trên cùng snapshot. Giữ riêng các tiêu chí chưa đạt bên dưới. Xem [CODEX.md](CODEX.md) và [đối chiếu 41 điểm yếu, 27 cờ](deliverables/review-2026-12-16-1048-synthesis-d9fe2a86/REPORT.md).

## Mốc xuất phát

Dùng **local main** của `D:/PROJECT/NCKH/ACL27-P05-ERRATA-ce761f`. Kiểm tra `git status -sb`, `git log -1 main` và `git show main:PLAN-TO-4.md`. Nếu worktree mới thiếu file, tạo nhánh làm việc từ local main sau khi bảo toàn thay đổi đang có. Đừng lấy nhầm kế hoạch ngày 14/12 hay bản trên remote.

| Vòng 16/12 | R1 | R2 | R3 | Tệp đầy đủ |
|---|---|---|---|---|
| Claude Sonnet 5.5 | [3](deliverables/review-2026-12-16-1003-sonnet-d9fe2a86/review-r1.md) | [3](deliverables/review-2026-12-16-1003-sonnet-d9fe2a86/review-r2.md) | [3](deliverables/review-2026-12-16-1003-sonnet-d9fe2a86/review-r3.md) | [Báo cáo](deliverables/review-2026-12-16-1003-sonnet-d9fe2a86/REPORT.md) |
| GPT-6.3 Astra | [3](deliverables/review-2026-12-16-1042-astra-d9fe2a86/review-r1.md) | [3](deliverables/review-2026-12-16-1042-astra-d9fe2a86/review-r2.md) | [3](deliverables/review-2026-12-16-1042-astra-d9fe2a86/review-r3.md) | [Báo cáo](deliverables/review-2026-12-16-1042-astra-d9fe2a86/REPORT.md) |

Cùng [PDF đã chấm](deliverables/review-2026-12-16-1042-astra-d9fe2a86/submitted.pdf) 34 trang, SHA-256 `d9fe2a86812a885c5b4ba637759cc3c5eac8270dcd07b612125ba46f9aba5af2`, trùng bản ở `ce8b47f`. Manifest Sonnet ghi `3f2449f` với thay đổi chưa commit tại lúc chấm. Hai model đọc cùng bản trích văn bản, có chú thích hình. Đây là hai vòng mô phỏng. Không dùng P(accept) làm xác suất thật.

## Giữ ba đóng góp cùng trả lời hai câu hỏi

1. **Truy vết cách chấm (RQ1).** Sau khi nạp dữ liệu, task giữ câu nào, trình bày lựa chọn nào và thực sự cho điểm đáp án nào?
2. **Đo ảnh hưởng (RQ2).** Cố định dự đoán, tách thay đổi tập câu khỏi thay đổi điều kiện nhận điểm. Báo cả tăng, giảm, chênh lệch ròng và mẫu số.
3. **Tái lập.** Cho người đọc cách kiểm tra phiên bản, câu giữ lại, đáp án được chấp nhận và từng phán quyết. Tách kiểm tra bảng có sẵn khỏi dựng lại từ nguồn.

## P0.1 · Đánh giá đủ bộ với câu trả lời tự sinh

**Câu hỏi.** Khi model tự sinh văn bản và hệ thống phải trích đáp án, chính sách chấm còn làm thay đổi bao nhiêu phán quyết? [Hai lượt công khai](release/PUBLIC.md) dùng cùng 342 câu và năm khóa thay. [Thử nghiệm Qwen](release/QWEN14.md) giới hạn A–D. Giữ các kết quả này làm đối chiếu.

- [ ] Đọc [quy trình native](release/NATIVE.md) và quyết định tìm nguồn trong vault ngày 15/12 lúc 11:53 và 12:40. Kiểm kê nguồn có từng câu, đầu ra gốc, cách trích, điểm và cấu hình. Ưu tiên một lượt độc lập đầy đủ, kiểm được tổng công bố. 5.055/5.700 là điểm tổng công bố, chưa có đủ phản hồi gốc để tái dựng. Các lượt nhỏ độc lập có thể báo riêng nếu có đủ phản hồi và điểm từng lượt. Không ghép log, nội suy từ tổng hoặc mở lại liên hệ đã rút.
- [ ] Nếu thiếu nguồn phù hợp, thiết kế lượt chạy mới trên một model instruct hiện đại. Ghi trước checkpoint, tokenizer, task và revision dữ liệu, prompt, cách sinh, giới hạn token, bộ trích, xử lý câu trống, cách gộp và tài nguyên. Thử nhỏ để kiểm đường đi của dữ liệu và ước lượng chi phí rồi chạy đủ 57 môn × 100 câu. Gắn nhãn thí nghiệm tự chạy.
- [ ] Lưu riêng văn bản thô, ID, lựa chọn có thứ tự, kết quả trích, lỗi trích, quyết định giữ câu, đáp án được chấp nhận, phán quyết và hash. Kiểm cả trường hợp trống, nhiều đáp án, văn xuôi. Ghi riêng task dùng likelihood. Nếu chỉ chấm lại bằng quy tắc của task khác, gọi rõ là chấm lại giả định.
- [ ] Giữ nguyên văn bản để đo sai khác do trích. Tiếp theo giữ nguyên lựa chọn đã trích để đo thay đổi do grader. Đo lọc riêng. Đối chiếu mốc 5.700 → 5.330 và 5.679 câu sau loại 21 câu đổi lựa chọn. Kiểm lại đầu vào để xác định tập ghép thực tế, tránh áp cứng mốc 5.669 của thí nghiệm cũ. Không cộng hai hiệu ứng khác mẫu số.

**Đủ để viết** khi có bảng đối soát từ 5.700 ID tới tổng điểm, số không trích được, tăng/giảm theo cơ chế, kiểm tra tái lập và mô tả giới hạn. Báo cả kết quả bằng 0. Một checkpoint chưa cho biết tần suất ngoài thực tế.

## P0.2 · Kiểm cơ chế trên một họ ngoài MMLU

Tác giả duyệt giữ MMLU-Redux cho hai RQ, SVAMP-Platinum cho RQ2 và CMIMC 2025 cho RQ1 về phiên bản và RQ2 về đổi khóa. Đã đưa vào thân bài. Xem [mã tái lập](release/CROSS_BENCHMARK.md). Hai ca mới chạy trên phản hồi cố định với bộ chấm chạy local. CMIMC dùng hai revision, nên vẫn giữ riêng tiêu chí hai bộ chấm đọc cùng snapshot bên dưới.

- [ ] Chốt danh sách ứng viên và điều kiện trước khi xem kết quả. Bắt đầu từ các task đã kiểm kê có trường đính chính và từ hai implementation độc lập trở lên. Lưu task, phiên bản, file/hash, lý do loại và trường hợp khớp hoàn toàn.
- [ ] Đối chiếu ID, đề và lựa chọn sau loader. Đưa cùng phản hồi vào scorer gốc. Can thiệp riêng trường gốc và trường đính chính, kèm câu đối chứng, để xác định nguồn khác biệt. Phân biệt lọc, trích đáp án, chấm và đổi dữ liệu.
- [ ] Nếu phát hiện cùng dữ liệu nhưng chấm khác, cung cấp ví dụ tối thiểu chạy lại được và thống kê trên toàn tập đủ điều kiện. Nếu không, công bố phạm vi tìm kiếm và giới hạn kết luận ở Redux. [GSM8K](release/GSM8K.md) và [MMLU-Pro](release/PRO.md) minh họa các cơ chế khác.

## P1.1 · Tách cơ chế và kiểm tra từng cặp đảo hạng

Đã tái lập từ 169 bộ likelihood đã kiểm hash và chấm riêng lựa chọn cuối của bảy checkpoint. Xem [hướng dẫn xuất bảng và biên điểm](release/PANEL.md#grading-mechanisms-and-pair-margins). Dùng [bảng thay đổi](release/study/grading_changes.csv), [đếm theo model](release/study/native_model_counts.csv), [panel bổ sung](release/PANEL.md) và [quy trình tính điểm](release/SCORES.md).

- [x] Xuất riêng hai panel 69 và 100. Nhóm 100 có 83/3/14 khi thay khóa, 98/2/0 khi kết hợp và 97/1/2 khi khôi phục bốn khóa fallback. Mỗi panel báo số model tăng/hòa/giảm, điểm trung bình và số phán quyết đổi khi chỉ thay khóa, chỉ mở rộng đáp án, kết hợp và tắt fallback. Lặp lại khi bỏ virology. [Đã kiểm trên 69](deliverables/review-2026-12-16-1042-astra-d9fe2a86/coordinator-checks.json) có 65/0/4 khi chỉ thay khóa và 69/0/0 khi kết hợp. Bốn chú giải văn xuôi góp 149/621 lượt tăng do mở rộng.
- [x] So ID từng cặp và biên điểm trước/sau. Trong 8 cặp đảo ban đầu, lần lượt 5/6/0/2 cặp cũng đảo khi loại 10 đầu vào lệch, khôi phục bốn khóa fallback, chọn cực đại cuối hoặc chia đều. Hợp 13 cặp, giao rỗng. Chỉ xét đổi đáp án nội bộ nhóm 69.
- [x] Nêu phiên bản ngay cạnh 5.680/391.851 phán quyết đổi, ròng +3.004 ở bản audit so với +3.033 ở EvalScope 1.9.0. Giữ Bảng 6, nói rõ +76/−18 dùng lựa chọn EvalScope. Phân biệt điểm grader cấp với độ đúng của khóa. Không suy ra đảo hạng đã công bố.

## P1.2 · Giữ kiểm kê và linter ở vai trò hỗ trợ

- [x] Bảng 7 tách 47 Other thành 27/6/6/8. Trong 12 bản đủ ngày, chỉ năm đối chiếu đính chính, đều GSM8K. Tách ba ID kế thừa ProX và một khớp Arabic phụ thuộc embedding. Không suy ra ý định từ thiếu câu.
- [x] [Bảng 18](manuscript/sections/appendix_b_details.tex) đối soát 2.611 yêu cầu. Dùng mặc định CLI 0,62 (2.385 khớp, 211 bỏ qua) và báo riêng 0,65 (2.335 khớp, 262 bỏ qua). Thêm 50 khớp và một xóa nhầm hàng Hindi. Tệp ứng viên có thể chứa REVIEW. Khớp cấu trúc không xác minh nghĩa. Không dùng lại phiếu W2/W5.
- [x] [Đối chiếu 27 cờ](deliverables/p12-audit/README.md) theo §4 bản tổng hợp, gồm định nghĩa, mẫu số, nhãn Hình 3, năm dòng dùng embedding và hai lỗi khoảng trắng phát hiện riêng.

## Chốt phiên bản tiếp theo

- [x] Tách phần đã đo, phần chưa xác minh và kết quả âm. Cập nhật bài và tài liệu tái lập bằng tiếng Anh. Giữ thân bài đúng 8 trang, Limitations đầu trang 9. Không mở rộng thêm hàng trăm model, encoder, census hoặc chiến dịch đánh giá người ở vòng này.
- [x] Chạy bộ kiểm trong [CODEX.md](CODEX.md), gồm pipeline, verify_study, pytest, build_release --check và check_submission. Kiểm cả [ZIP giải nén](release/README.md). Loại hồ sơ review nội bộ khỏi gói ẩn danh.
- [x] Chấm mô phỏng ngày 17/12 trên d59aae2, PDF C7B83B29, cùng bản trích và ba hồ sơ mỗi nhóm. Astra xhigh 3/3/3. Sonnet xhigh lỗi liên kết cấu hình trước khi gửi bài, thay bằng Sonnet 5.5 high 2/3/3. Không có phiếu ≥4. So sánh Sonnet khác cấu hình. Bản sửa sau chấm đã làm rõ các mẫu số và phạm vi, chưa được chấm lại. Xem [đối chiếu](deliverables/p12-audit/README.md).

**Ghi chú lưu trữ.** Hai thư mục giữ nguyên review, điểm, PDF và văn bản trích. Bản Git dùng đường dẫn tương đối trong brief và manifest Astra, bỏ log biên dịch và đổi liên kết tới vòng 15/12 thành chữ. Script Astra giữ số so sánh 15/12 từ results.json. Dùng bản gốc trong kho artifact nếu cần kiểm hash brief ban đầu.
