# Task #6 · Dùng chung tiêu chí ghi nhận câu bị loại

Current measurement: [parent-specific census repair](PARENT_AWARE.md), implemented
in `parent_aware.py` and exported in `results-parent-aware/`. The narrative below
and `results/` preserve the historical comparison. In particular, the former
Ellamind classification change does not apply to the corrected descriptive
end-state estimand, which retains verified inherited Platinum removals separately
from eligible child-edge coverage.

**Một bản sao đổi phân loại.** Với bản GSM8K-Platinum đa ngôn ngữ của Ellamind, tỷ lệ bản sửa được ghi nhận giảm từ **95,37% xuống 44,44%**, qua ngưỡng phải **lớn hơn 50%**. Nhóm 120 bản sao thông thường giữ nguyên toàn bộ nhãn. Mức ghi nhận chính thay đổi ở 8 trong 192 dòng của toàn bộ bảng kiểm kê. Bảng này gồm cả bản gốc, bản sửa, bản sao và tác vụ chấm điểm.

| Nhóm | Quy tắc đã công bố | Quy tắc chung |
|---|---:|---:|
| Bản sao thông thường đủ điều kiện | 1/120 | 1/120 |
| Trong số đó, phát hành sau bản sửa | 1/47 | 1/47 |
| ↳ Thuộc nhóm sửa lỗi | 1/39 | 1/39 |
| ↳ Thuộc nhóm phiên bản kế tiếp | 0/8 | 0/8 |
| Bản sao xây trực tiếp từ bộ đã sửa | 2/5 | 1/5 |
| Gộp 47 bản phát hành sau và 5 bản xây từ bộ đã sửa | 3/52 | 2/52 |

Các tử số trên áp dụng công thức của bài. Global-MMLU-Lite vẫn là trường hợp duy nhất vượt 50% trong nhóm 120. Khi áp thêm quy tắc dành cho bộ rút gọn, trường hợp này vẫn **chưa xác định**. Bản sao không đổi trực tiếp đáp án nào trong 100 câu sai khóa. Với mức lược bỏ chung của nó, số câu sai khóa kỳ vọng còn lại chỉ là 3,71, dưới ngưỡng 5. Theo cách đọc này nhóm 120 có 119 âm và 1 chưa xác định. Nhóm 47 có 46 âm và 1 chưa xác định.

## Vì sao Ellamind đổi nhãn?

Cả 9 cấu hình đều bỏ đủ 110 câu mà Platinum chỉ định loại. Mỗi cấu hình còn có 10 đề xuất đổi đáp án, tổng cộng 120 bản sửa cần xét. Bốn cấu hình giữ cả 1.209 câu so sánh và áp dụng đủ 10 lần đổi đáp án. Năm cấu hình còn lại chỉ giữ 100 trong 1.209 câu so sánh, đồng thời bỏ cả 10 câu cần đổi đáp án. Với năm cấu hình nhỏ, việc bỏ đủ 110 câu bị đánh dấu có cùng giá trị Fisher thô theo hai cách tính. Thay đổi đến từ nhóm phép kiểm dùng để chỉnh Holm.

| Nhóm cấu hình | Câu đánh dấu bị bỏ | Câu so sánh bị bỏ | Holm trong họ GSM8K | Holm chung | Kết quả mới |
|---|---:|---:|---:|---:|---|
| 4 cấu hình đầy đủ | 110/110 | 0/1.209 | <0,001 | <0,001 | Ghi nhận |
| 5 cấu hình rút gọn | 110/110 | 1.109/1.209 | 0,0142 | 0,0785 | Dưới mức bằng chứng yêu cầu |

Quy tắc cũ ghi nhận 1.030/1.080 cặp bản sửa–cấu hình. Quy tắc chung ghi nhận 480/1.080, tất cả ở bốn cấu hình đầy đủ. Đây là thay đổi trong cách diễn giải cùng một bản dữ liệu.

## Hai trường hợp reviewer nêu

- **MMLU-STEM** giữ nguyên 20,30% theo 100 câu sai khóa, và 29,06% khi tính mọi loại bản sửa. Tỷ lệ qua phép kiểm thống kê về việc bỏ câu, nhưng vẫn dưới ngưỡng 50% để phân loại bản sao.
- **MMLU-Redux tiếng Tây Ban Nha** giữ nguyên 0/100 theo kết quả chính. Khi xét cả 373 bản ghi, mức ghi nhận giảm từ 3/373 xuống 0/373. Tác vụ lm-eval đọc bản tiếng Tây Ban Nha kế thừa kết quả đó.

## Phép so sánh

Với mỗi cặp bộ dữ liệu–cấu hình, lập bảng 2×2 gồm số câu bị đánh dấu đã bỏ/giữ và số câu so sánh đã bỏ/giữ. Dùng Fisher chính xác một phía theo hướng bỏ nhiều câu bị đánh dấu hơn, chỉnh Holm một lần cho toàn bộ 766 bảng đủ hai nhóm, và yêu cầu giá trị đã chỉnh nhỏ hơn 0,05 cùng tỷ lệ bỏ ở nhóm đánh dấu cao hơn. Các bảng không có câu bị bỏ vẫn vào phép chỉnh với p = 1. Có 305 bảng từ nhánh truy vết MMLU, 66 từ phần MMLU bổ sung và 395 từ các họ khác. Tổng cộng 83 bảng qua điều kiện. Đơn vị là bản sao và cấu hình trong kiểm kê. Các cấu hình có thể chia sẻ nội dung. Tác vụ chỉ tải lại dữ liệu kế thừa quyết định của bản nguồn, không tạo thêm phép kiểm.

Quy tắc chung giữ loại câu đã xác định trong từng benchmark, điểm cho sửa trực tiếp, công thức ghi nhận phần lược bỏ vượt mức, mẫu số từng bản sao và ngưỡng phân loại. Với MMLU truy vết, quy tắc chung tính cả bảng 2×2 và phần vượt mức riêng từng cấu hình. Để kiểm tra ảnh hưởng của bước này, phép so sánh thứ hai giữ nguyên cách gộp theo đa số từng câu và trọng số tín dụng cũ của MMLU, chỉ đổi phép kiểm và phạm vi chỉnh Holm. Với 503 phép kiểm, phân tích thứ hai cũng cho đúng một trường hợp đổi nhãn là Ellamind. Giá trị Holm ở năm cấu hình nhỏ là 0,0507, sát ngưỡng hơn so với 0,0785 ở cách tính theo cấu hình.

Trước khi so sánh, chương trình khôi phục được cả mức ghi nhận chính lẫn mức ghi nhận mọi bản sửa trên đủ 192 dòng gốc (sai số tuyệt đối tối đa được phép là 10⁻⁸ bản sửa). Phép đối soát độc lập kiểm tra lại các giá trị Fisher bằng xác suất đuôi siêu bội, kết quả chỉnh Holm bằng statsmodels, và mã SHA-256 của bảy tệp đầu vào. Phân tích kiểm tra độ nhạy của kết luận theo quy tắc thống kê. Ý định của người duy trì cần bằng chứng riêng.

## Tái lập và đọc kết quả

Hai cột `published` và `common` dùng cùng ảnh chụp kiểm kê gốc để tách ảnh hưởng của quy tắc bỏ câu. Điểm trực tiếp của các harness được giữ ở phiên bản kiểm kê đó. [Bằng chứng chạy harness](../redux-runtime/README.md) ghi riêng kết quả cập nhật của EvalScope và lighteval.

Khi chỉ giữ các phép kiểm có cặp `family, copy` đạt `rule_ok` trong bảng kiểm kê, còn 727/766 cấu hình. Chỉnh Holm lại trên 727 cấu hình giữ nguyên cả 727 quyết định ghi nhận việc bỏ câu, trong đó 60 cấu hình đạt. Với cách gộp MMLU cũ, còn 478/503 phép kiểm, 40 đạt và cũng không có quyết định nào đổi. Các số này nằm ở mục `inclusion_rule_only` trong [kết quả](results/summary.json).

Chạy từ thư mục này, dùng thư mục artifact chứa dữ liệu lưu trữ của dự án. Lệnh đọc các bảng đếm và trạng thái đã lưu.

```sh
python compare.py --artifact /path/to/artifact --output results-replay
python render.py results-replay harmonised_removal.tex
```

- [Bảng từng bản sao](results/copies.csv) ghi tỷ lệ dưới dạng số từ 0 đến 1. `published` là quy tắc gốc, `common` là quy tắc chung từng cấu hình, `gate_only` giữ cách gộp MMLU. Hậu tố `_all` dùng toàn bộ bản ghi. Cột `changed_credit` dùng sai số làm tròn 10⁻⁹, còn `changed_label` xét việc vượt ngưỡng 0,5.
- [766 bảng theo cấu hình](results/common_tests.csv) và [503 bảng khi giữ cách gộp MMLU](results/gate_only_tests.csv) ghi bốn ô, p thô, p sau Holm và kết quả qua ngưỡng. Theo thứ tự, a/b là số câu đánh dấu bỏ/giữ, c/d là số câu so sánh bỏ/giữ.
- [Tóm tắt, phiên bản thư viện và mã kiểm tra đầu vào](results/summary.json). Mã lần chạy là `080c5854-9784-4cd6-918e-0ea53ce82429`, commit `a8e1850`.
