# Lịch sử cập nhật dữ liệu của 67 bản sao

Ở mốc chính của census, **20/67 bản sao có thay đổi file dữ liệu sau lần công bố đầu**. Trong số đó, **1/20** mang đính chính ở snapshot theo nhãn `carries` của census. Khi chỉ thay mốc HumanEval từ 02/05/2023 sang ngày phát hành HumanEval+ v0.1.10 (01/05/2024), kết quả toàn mẫu là **19/66**.

## Số liệu cho Appendix A

| Nhóm | Có đổi file | Không thấy đổi | Chưa xác định | Mang đính chính trong số có đổi | Số ngày từ mốc correction đến snapshot, trung vị (min–max) |
|---|---:|---:|---:|---:|---:|
| `post` | 10/47 | 37/47 | 0/47 | 1/10 | 815 (588–1.297) |
| `pre_mod` | 10/20 | 10/20 | 0/20 | 0/10 | 815 (588–1.297) |
| Tổng | 20/67 | 47/67 | 0/67 | 1/20 | 815 (588–1.297) |

Nhóm `post` gồm các bản có repo tạo sau mốc correction của family. Tính từ ngày tạo repo, 47 bản này có trung vị **541 ngày** đến snapshot (58–1.262). Nhóm `pre_mod` gồm các bản có repo cũ hơn và có hoạt động sau mốc correction. Mỗi bản sao census đóng góp một dòng, kể cả khi dùng chung repo. Số ngày đo đến snapshot. Lịch sử Git cho biết file nào đã đổi. Nhãn `carries` cho biết nội dung tại snapshot có đáp ứng quy tắc chính của census hay không. Bản duy nhất thỏa cả hai là `CohereForAI/Global-MMLU-Lite`, do mẫu loại bỏ có chọn lọc.

Kết quả nằm trong [Appendix A](../../manuscript/sections/appendix_a_copies.tex), mục *Changes to the audited data files*.

## Kiểm tra bằng một lệnh

Mở terminal trong thư mục chứa `reproduce.py`, rồi chạy lệnh dưới đây với Python 3 và Git trên PATH. Gói đã được kiểm bằng Python 3.14.7 và Git 2.55.0 trên Windows. Lệnh mặc định dùng gói metadata đi kèm và chạy ngoại tuyến.

```sh
python reproduce.py --output reproduced
```

Lệnh tạo thư mục mới `reproduced/` chứa bốn CSV đã đối chiếu với bản giao sau khi chuẩn hoá dấu xuống dòng. Khi chạy lần nữa để kiểm tra, dùng `python reproduce.py` hoặc chọn tên thư mục đầu ra mới. Quy trình chạy trong thư mục tạm riêng.

1. Dựng roster từ các bảng census và đối chiếu 47 bản `post` với `census_breakdown.csv`. Khôi phục metadata Git từ [git-packs.zip](inputs/git-packs.zip), ghim từng SHA rồi chạy `check_history.py --all`. Script lần theo lịch sử first-parent và đối chiếu đúng file, config, split. Đầu ra **trước phân xử** có 18 `changed`, 47 `no_change`, 2 `undetermined`.
2. Chuẩn hoá thứ tự cột theo header CSV gốc. Ghép 20 ô trong [proposed_edits.csv](review/proposed_edits.csv) bằng `(family, copy, repo_id)` và tên cột. Script kiểm tra tất cả `old_value` và SHA-256 của bảng trước phân xử trước khi ghi các `new_value`.
3. Dựng lại hai mốc từ **cả sáu** bản HumanEval đủ điều kiện. Với mỗi mốc, lấy các bản thuộc `post` hoặc `pre_mod`, rồi cộng với các family khác trong bảng đã phân xử. Xuất bảng tổng hợp từ các dòng cuối.

Cuối lượt chạy, script in kết quả sau.

```text
HumanEval reference 2023-05-02: HumanEval 2/4, entire audit 20/67
HumanEval reference 2024-05-01: HumanEval 1/3, entire audit 19/66
Verified all four CSVs after normalizing line endings. Final audit SHA-256 faf84a7e7ce8c954e5b4150963fdefa98f87b947d38b68ea727862257866e2c2
```

Để đối chiếu trực tiếp với các file của bản lưu đầy đủ, thêm `--archive "đường/dẫn/ACL27-P05-ERRATA-ce761f/artifact"`. Thêm `--git-cache "đường/dẫn/cache"` nếu muốn dùng cache Git riêng. Tùy chọn này lấy từ Hugging Face các SHA còn thiếu trong cache. Bản chạy mặc định đọc tên file và checksum lưu trong [raw_inventory.csv](inputs/artifact/raw_inventory.csv) cho các loader cần liệt kê file cục bộ. Danh sách này trích từ `SHA256SUMS.txt` của bản lưu đầy đủ. Các loader dựa trên manifest đọc trực tiếp manifest đã đóng gói. Git pack chứa commit và cây thư mục để so các phiên bản file.

## Tra một bản sao

| File | Dùng để tra |
|---|---|
| [audit_67.csv](audit_67.csv) | Bảng chính thức sau phân xử. Có ngày correction, ngày tạo repo, ngày snapshot, SHA ghim, số ngày, lần upload đầu khi biết, kết luận, commit và file bằng chứng, cùng nhãn `carries`. |
| [group_summary.csv](group_summary.csv) | Tử số và mẫu số cho từng nhóm, trung vị và khoảng ngày. Các cột `days_from_creation` chỉ áp dụng cho nhóm `post`. |
| [audit_paths.csv](audit_paths.csv) | 4.904 cặp bản sao–đường dẫn. Lọc bằng `family`, `copy` và `pinned_sha` để tìm config, split và đường dẫn vật lý. |
| [humaneval_date_sensitivity.csv](humaneval_date_sensitivity.csv) | Sáu bản HumanEval với các cột `old_*` và `new_*`, gồm cả bản ngoài hai nhóm và bằng chứng tại mỗi mốc. |
| [light_comparison.csv](review/light_comparison.csv) | Lượt rà độc lập đồng thuận với lượt đầu ở 65/67 kết luận cấp file. |
| [decisions.csv](review/decisions.csv), [evidence.csv](review/evidence.csv), [proposed_edits.csv](review/proposed_edits.csv) | Sáu phán quyết, 43 mục bằng chứng và 20 ô sửa. Ghép `evidence_ids` với `evidence_id` để lần từ một ô sửa đến nguồn. Đường dẫn bằng chứng cục bộ tính từ thư mục `review/`. |

**Các trường hợp cần giải thích.** Với `sarvamai/mmlu-indic (en)`, việc tách shard tiếng Anh là thay đổi cấp file. Cả 14.042/14.042 bộ câu hỏi, lựa chọn theo thứ tự và đáp án khớp với phần tiếng Anh của file cũ, kể cả số lần lặp. Với `tasksource/mmlu`, loader ban đầu đọc CSV trong archive ngoài. Ngày 18/07/2025, repo đưa 57 Parquet test lên Hub. Checksum lịch sử của archive còn thiếu nên kết luận dừng ở cấp file. Bốn phán quyết còn lại giữ nhãn ban đầu. Cả 67 bản có kết luận cấp file. Ngày upload đầu còn thiếu ở `tasksource/mmlu`, `LumiOpen/opengpt-x_mmlux` và `LumiOpen/opengpt-x_truthfulqax`.

**Hai mốc HumanEval.** GitHub ghi v0.1.10 phát hành lúc **22:59:34 UTC ngày 01/05/2024**. `codeparrot/instructhumaneval` chuyển từ `post / changed` sang ngoài nhóm vì lịch sử tới SHA ghim kết thúc ngày 13/06/2023. `bigcode/humanevalpack [mirror]` giữ `pre_mod / changed`. Commit ngày 01/05/2024 xảy ra lúc 20:18:20 UTC, trước giờ phát hành. Commit ngày 19/08/2025 chuyển Python test sang Parquet vẫn đủ điều kiện. File OpenCompass thiếu lịch sử phiên bản và nằm ngoài mẫu số ở cả hai mốc. [Release chính thức](https://github.com/evalplus/humanevalplus_release/releases/tag/v0.1.10) · [Commit chuyển sang Parquet](https://huggingface.co/datasets/bigcode/humanevalpack/commit/9a41762f73a8cb23bb5811b73d5aab164efcf378)

## Độ nhạy theo bản phát hành trong nhóm 14 bản sao

Chạy từ gốc repo bằng Python 3.12 và Git. Lệnh đọc gói lịch sử ngay trong kho và dựng lại [bảng thời gian](../../release/study/timing.csv).

```sh
python analyses/copy-update-history/timing.py
python release/reproduce/verify_study.py
```

[Bảng phiên bản](../../release/study/releases.csv) lưu URL nguồn, ngày UTC và SHA-256 của từng tệp sửa. Hai bản EvalPlus dùng ngày công bố gói phiên bản, không suy ra ngày sớm nhất của từng bài kiểm thử. Với GSM8K và GoldenSwag, đối chiếu mã blob tại commit tải dữ liệu với commit ghim. Với TruthfulQA, đối chiếu SHA-256 của CSV ở lần sửa với bản ghim.

Mỗi bản sao chỉ được tính một lần. Theo nhánh cha thứ nhất đến SHA ghim, tìm commit bắt đầu chuỗi liên tục có cùng blob ở từng đường dẫn được kiểm. So ngày UTC sớm nhất và muộn nhất với mốc phiên bản. Chỉ tính vào nhóm sau khi tất cả tệp đều muộn hơn mốc và biết ngày tải lên tại kho đó. Khi lịch sử được kế thừa, ngày commit vẫn có trong bảng để đối chiếu nhưng độ trễ bị bỏ trống. Không dùng thời điểm sửa README làm thời điểm cập nhật dữ liệu.

Trong 97 đường dẫn của 14 bản sao, 12 bản có dữ liệu sau mốc từ 10 đến 691 ngày và 0 bản đạt tiêu chí mang bản sửa. InstructHumanEval có dữ liệu trước mốc 329 ngày. Một bản TruthfulQA thiếu mốc tải lên tại kho hiện tại. Đây là kiểm tra độ nhạy bổ sung, giữ nguyên định nghĩa Post trong census. Không suy ra người duy trì đã biết đến bản sửa.
