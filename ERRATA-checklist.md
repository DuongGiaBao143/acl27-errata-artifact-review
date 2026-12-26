# ERRATA · Checklist bản nộp

| Xong | Mã | Công việc | Mô tả ngắn |
|:---:|:---:|---|---|
| ☑ | [H03](#h03) | Giao phiếu chấm | Phân người theo ngôn ngữ hoặc môn, ghi hạn trả. |
| ☑ | [H04](#h04) | Chấm 110 cặp dịch | Kiểm tra nghĩa câu hỏi và ghép từng phương án. |
| ☑ | [H05](#h05) | Chấm 28 câu đổi đáp án | Đã nhận đáp án và giải thích. Chưa kiểm chứng từng nguồn. |
| ☑ | [H06](#h06) | Khóa phiếu và giữ nguyên đánh giá | Giữ riêng 10 bất đồng và 8 ca thiếu thông tin. Không phân xử thêm. |
| ☑ | [H07](#h07) | Đối chiếu bản vá | Tách sai câu, sai phương án, chưa rõ và bỏ qua. |
| ☑ | [H08](#h08) | Đối chiếu đáp án | Báo riêng 22 câu Virology và 6 câu các môn khác. |
| ☑ | [H09](#h09) | Tính độ bất định | Áp trọng số từng tầng và báo ảnh hưởng của ca chưa rõ. |
| ☑ | [H10](#h10) | Đưa kết quả chấm vào bài | Cập nhật kết quả, phụ lục, giới hạn và đạo đức. |
| ☑ | [F03](#f03) | Đồng bộ nội dung bài | Ghép kết quả chấm sau khi khóa phiếu, rà các con số. |
| ☑ | [F04](#f04) | Kiểm tra ZIP cuối | Đóng gói lại, chạy test và lưu mã kiểm tra SHA-256. |
| ☑ | [F05](#f05) | Kiểm tra PDF cuối | Dựng lại, kiểm 8 trang thân bài, bảng và ẩn danh. |
| ☑ | [F06](#f06) | Đồng bộ bản nộp | Đã đối chiếu mã V1 và xác nhận bản thảo trên main local trùng với GitHub. |
| ☐ | [F07](#f07) | Chấm thử cuối | Khóa PDF và tiêu chí, chạy một lượt với ba reviewer. |
| ☑ | [A06](#a06) | Thử ZIP trên máy sạch | Cài mới và tải lại dữ liệu công khai, không cần token. |
| ☑ | [A07](#a07) | Kiểm tra dữ liệu dựng lại | Dữ liệu khớp các trường kiểm tra. V1 tìm thấy 341 lỗi. |
| ☑ | [A08](#a08) | Kiểm tra gói ẩn danh | Kiểm 28 tệp và checksum trong ZIP độc lập. |
| ☑ | [T02](#t02) | Chốt phạm vi phân tích thời gian | Giữ mẫu chính, kiểm độ nhạy riêng cho 14 bản sao. |
| ☑ | [T03](#t03) | Tra ngày phát hành | Đối chiếu năm phiên bản với 97 đường dẫn. |
| ☑ | [T04](#t04) | Tính độ trễ | 0/12 bản sau mốc mang bản sửa. Một bản trước, một chưa rõ. |
| ☑ | [A01](#a01) | Đóng gói A1 | Gom mã V1, bảng nghiên cứu và tệp kiểm tra. |
| ☑ | [A02](#a02) | Ẩn danh dữ liệu | Xuất 100 phiếu, 192 mục và che 31 kho cá nhân. |
| ☑ | [A03](#a03) | Kiểm số liệu ngoại tuyến | Tính lại các số chính từ bảng đã lưu. |
| ☑ | [A04](#a04) | Dựng dữ liệu từ kho sẵn có | Đối chiếu MMLU và hai định dạng bản ghi. |
| ☑ | [A05](#a05) | Chạy test A1 ban đầu | Kiểm thử cả trong kho và sau giải nén riêng. |
| ☑ | [H01](#h01) | Lấy mẫu bản dịch | Chọn 83 lần sửa và 27 lần bỏ qua theo tầng. |
| ☑ | [H02](#h02) | Lấy mẫu đổi đáp án | Tách 28 câu chấm mù khỏi khóa đối chiếu. |
| ☑ | [P01](#p01) | Viết lại phần mở đầu | Đặt chính sách chấm của các harness làm trọng tâm. |
| ☑ | [P02](#p02) | Kiểm hai mức chênh | Phân biệt hai phép so sánh 2,13 và 1,09 điểm phần trăm. |
| ☑ | [P03](#p03) | Thêm bảng đơn vị và mẫu số | Giải thích mỗi bảng đếm đối tượng nào. |
| ☑ | [P04](#p04) | Sửa diễn giải kiểm định | Nêu rõ 3 trong 4 phép kiểm đạt ngưỡng sau hiệu chỉnh. |
| ☑ | [P05](#p05) | Làm rõ độ phủ | Đặt số ca chưa rõ và bỏ qua cạnh tỷ lệ 99,86%. |
| ☑ | [B01](#b01) | Cố định V1 | Dùng V1 cho kết quả chính và giữ nguyên ngưỡng 0,65. |
| ☑ | [B02](#b02) | Chuẩn bị baseline | Kiểm tra ba encoder và hiệu chỉnh trên tiếng Đức. |
| ☑ | [B03](#b03) | Chạy so sánh | Hoàn tất 16 bản dịch và 6 biến thể có kiểm soát. |
| ☑ | [B04](#b04) | Đối chiếu kết quả | Kiểm tra từng cấu hình và các dòng chênh lệch. |
| ☑ | [B05](#b05) | Lập bảng lỗi | Tách lỗi, ca chưa rõ và lượt bỏ qua theo phương pháp. |
| ☑ | [B06](#b06) | So sánh độ phủ và rủi ro | Đối chiếu số lượt vá và cờ sai ở từng ngưỡng. |
| ☑ | [B07](#b07) | Ghép baseline vào bài | Cập nhật §5.5, phụ lục B và gói A1. |
| ☑ | [T01](#t01) | Xác định nhóm W4 | Tách 14 bản sao có bộ dữ liệu sửa sẵn từ 47 mục Post. |
| ☑ | [F01](#f01) | Kiểm tra PDF sau B07 | Xác nhận thân bài kết thúc ở trang 8. |
| ☑ | [F02](#f02) | Lưu bản thảo vào main local | Đã tích hợp sáu phần TeX và PDF có bảng baseline. |

**40/41 việc đã xong · 1 việc còn mở** tính đến 14/12/2026. Còn F07 chấm thử cuối.

Bấm mã việc để xem cách làm. Khi hoàn thành, đổi ☐ thành ☑ trong bảng và thêm bằng chứng vào nhật ký. Số tổng cần cập nhật thủ công.

> Các đường dẫn bắt đầu bằng `preflight-v1/`, `repro-kit-a1/`, `validation-5b6ea49/` và `blackwell-v1-e4165ff2/` nằm trong mục Artifacts của dự án. Git chỉ lưu mã phân tích và số liệu tổng hợp của phần chấm. Giữ riêng khóa đối chiếu và phiếu chấm.

## 1. P0 · Gói tái lập A1 · W1

**Phụ trách đề xuất** — Kỹ thuật phát hành và một người thử độc lập.
**Điều kiện đóng** — Một người chỉ có ZIP và hướng dẫn có thể kiểm tra bảng kết quả, tải được nguồn cho phép truy cập và chạy thử trên dữ liệu thật. Ghi rõ phần nào chỉ kiểm được từ kết quả lưu.

- <a name="a01"></a>**A01** Gói A1 sau W4 có 28 tệp và một bảng SHA-256. Biên bản (`preflight-v1/report.md`).
- <a name="a02"></a>**A02** Xuất 100 phiếu bỏ nội dung lời giải và bảng điều khoản 192 mục. Ẩn 31 kho cá nhân. Có 11 mục không ghi nhận phiên bản từ nhà phát hành, cần giữ nhãn thiếu dữ liệu.
- <a name="a03"></a>**A03** Kiểm tra ngoại tuyến các số chính từ bảng đã lưu, gồm số lượng bản sao, phiếu đồng thuận, điểm theo chính sách và kết quả vá. Đây là phép đối chiếu số liệu, chưa chạy lại suy luận mô hình.
- <a name="a04"></a>**A04** Dựng lại từ kho dữ liệu gốc có sẵn và đối chiếu 14.042 câu MMLU, 373 bản ghi định dạng `errata-patch/2` và 9.618 bản ghi định dạng `errata-patch/3`. Theo A1, người dùng dựng bản ghi trên máy mình.
- <a name="a05"></a>**A05** Kiểm thử đã ghi nhận 74 test đạt trong kho. Khi giải nén riêng có 52 đạt, 2 bỏ qua. Xem biên bản A1 (`repro-kit-a1/report.md`) và kết quả kiểm tra số liệu (`repro-kit-a1/verified_study_headlines.json`).
- <a name="a06"></a>**A06** Đã thử trong Python 3.12.10 mới với cache dữ liệu trống. Tải đủ nguồn công khai không cần token. Đã lưu log và phiên bản thư viện.
- <a name="a07"></a>**A07** Đối chiếu các trường chính của 14.042 câu, 373 và 9.618 bản ghi. Kiểm tra SHA-256 bốn tệp GitHub. Lệnh V1 với `--joint-only` tìm thấy 341/341 lỗi trên bản lighteval/mmlu đã thử. Mã thoát 1 báo có lỗi dữ liệu.
- <a name="a08"></a>**A08** Chọn ZIP đính kèm để nộp ẩn danh. Đã thử giải nén riêng, kiểm tra 28 tệp và checksum, đường dẫn, thông tin tác giả, 31 tên kho đã che và phạm vi phân phối. Chưa tải lên cổng nộp bài. Kiểm tra lại sau lần đóng gói cuối ở F04.

Trong thư mục giải nén, dùng môi trường sạch và nguồn mà người kiểm tra được phép truy cập.

```sh
python -m pip install -r requirements-lint.txt
python -m pytest -q example code/test_errata_lint.py test_reproduce.py
python reproduce/verify_study.py
python -m pip install huggingface_hub datasets
python reproduce/hydrate_records.py --work-dir . --family all
python code/errata_lint.py --hf lighteval/mmlu --config all --split test --joint-only
```

Nguồn đối chiếu trong kho gồm `release/README.md`, `release/manifest.json`, `release/test_reproduce.py` và `release/reproduce/upstream_pins.json`. Không đưa các tệp chấm ở mục 2 vào ZIP A1.

## 2. P0 · Chấm mù độc lập · W2 và W5

**Phụ trách đề xuất** — Điều phối viên giữ khóa, người đọc song ngữ chấm W2, chuyên gia môn học chấm W5, nhóm thống kê tổng hợp.
**Điều kiện đóng** — Đã khóa phiếu, kiểm đủ hai lượt chấm mỗi ca, báo cáo các ca chưa kết luận và phân tích độ nhạy trong bản thảo.

Excel chấm mù (`validation-5b6ea49/ERRATA-blind.xlsx`) · CSV chia ngôn ngữ (`validation-5b6ea49/CSV-by-language.zip`)

**Chỉ điều phối viên mở** khóa, trọng số và mã lấy mẫu (`validation-5b6ea49/PRIVATE-coordinator.zip`). Không gửi khóa hoặc checklist có thông tin chọn mẫu cho người chấm trước khi khóa phiếu. Các phiếu có văn bản benchmark, dùng trong nhóm nghiên cứu.

| Phần | Đã chuẩn bị | Đủ hai phiếu | Cần xác minh |
|---|---:|---:|---|
| W2 | 110 cặp | 110/110 | Cùng câu hỏi và đúng ánh xạ phương án |
| W5 | 28 câu | 28/28 | Đáp án nào đúng theo chuyên môn |

- <a name="h01"></a>**H01** Chốt mẫu W2 ở ngưỡng 0,65 và chính sách chính. Có 83 lần sửa gồm 70 ca máy báo đúng, 3 ca báo sai và 10 ca chưa phân xử. Thêm 27 ca bỏ qua. Tổng cộng 110 cặp từ 87 câu tiếng Anh khác nhau.
- <a name="h02"></a>**H02** Xuất W5 gồm cả 22 câu Virology và 6 câu rút từ 46 câu còn lại trong tập 68. Tách kết quả máy khỏi phiếu chấm và lưu xác suất chọn theo tầng. Mẫu 28 câu chỉ kiểm chứng có mục tiêu.
- <a name="h03"></a>**H03** Đã chia sẵn 12 nhóm và thử công cụ kiểm phiếu bằng dữ liệu giả. Cách nhận phiếu (`validation-5b6ea49/TRA-PHIEU.md`). Phân công hai người độc lập cho mỗi ca nếu đủ chuyên môn. Ghi mã người, ngôn ngữ hoặc môn, ngày nhận và hạn trả. Nếu thiếu người, ghi rõ phạm vi thực tế và không tính ô trống là đã chấm.
- <a name="h04"></a>**H04** W2 chọn YES, NO hoặc UNSURE cho cùng nghĩa câu hỏi. Nếu YES, ánh xạ từng phương án tiếng Anh sang chữ tương ứng ở bản dịch. Giữ NONE, MULTI và UNSURE khi cần. Với câu khác hoặc chưa rõ, điền NA cho cả bốn ô. Ca tiếng Hindi có phương án trống giữ nguyên như nguồn.
- <a name="h05"></a>**H05** W5 chọn đáp án độc lập khi chưa thấy cả hai khóa, ghi lý do và nguồn có thể kiểm chứng. Giữ riêng trường hợp nhiều đáp án, không đáp án hoặc chưa đủ chứng cứ.
- <a name="h06"></a>**H06** Đã khóa 276 lượt đánh giá sau khi người chấm chỉnh sửa. Tính đồng thuận từ hai phiếu của mỗi ca. Giữ nguyên nhãn bất đồng hoặc chưa rõ và báo cáo riêng, không gán thêm đáp án.
- <a name="h07"></a>**H07** W2 đối chiếu dòng sửa thật, phương án đề xuất và phương án đã ghi. Tách sai câu, sai phương án, xóa không phù hợp và chưa rõ. Với skip, người chấm chỉ thấy ứng viên tham chiếu. Không cộng skip vào mẫu số độ chính xác của các lần sửa.
- <a name="h08"></a>**H08** W5 báo riêng nhóm Virology và các môn khác, số ủng hộ khóa cũ, khóa đề xuất, đáp án khác hoặc chưa rõ. Không suy từ 28 câu thành xác nhận đủ 100 đề xuất.
- <a name="h09"></a>**H09** Tổng hợp theo trọng số N/n trong từng tầng. Tách 2.151 lần sửa, 234 lần bỏ qua và 68 khóa. Báo số thiếu, tỷ lệ chưa rõ, giới hạn khi gán ca chưa rõ theo hai cực. Với tầng chỉ lấy một ca, cần nêu giả định hoặc bổ sung mẫu trước khi xem nhãn để tính phương sai. Không gọi hai giới hạn cực trị là khoảng tin cậy.
- <a name="h10"></a>**H10** Cập nhật §5.3–5.5, phụ lục B/D, Limitations và Ethics theo người tham gia thực tế. Thay các câu “chưa chấm” chỉ ở phần đã có dữ liệu. Giữ 99,86% là độ khớp với tham chiếu tự động.

### Kết quả trên phiếu đã chỉnh sửa, không phân xử thêm

| Nhóm | Đủ hai phiếu | Trùng nhãn | Khác nhãn |
|---|---:|---:|---:|
| Hindi | 28 | 27 | 1 |
| Yoruba | 27 | 26 | 1 |
| Bengali | 14 | 13 | 1 |
| Italian | 14 | 12 | 2 |
| Portuguese | 14 | 13 | 1 |
| Indonesian | 13 | 12 | 1 |
| Virology | 22 | 20 | 2 |
| Môn khác | 6 | 5 | 1 |

[Đồng thuận](analyses/human-validation/results/agreement.csv) · [Đối chiếu](analyses/human-validation/results/comparison.csv) · [Cách tính](analyses/human-validation/README.md)

Trong 18 ca chưa kết luận có 6 lần sửa, 9 ứng viên ở nhóm bỏ qua và 3 câu kiểm tra đáp án nguồn. Mỗi nhóm giữ nguyên mẫu số. Hai kịch bản độ nhạy cho biết kết quả thay đổi thế nào nếu toàn bộ ca chưa rõ trong nhóm được tính là không ủng hộ hoặc ủng hộ. Không cần điền thêm phiếu.

## 3. P0 · Bản thảo 8 trang · W6

**Phụ trách đề xuất** — Tác giả chính. Sáu phần đã vào `main` local. Kiểm tra lại bản nộp ở F05.

- <a name="p01"></a>**P01** Viết lại Abstract và Introduction theo hai câu hỏi về tập câu được tính điểm và đáp án được công nhận. Tách lần chạy dự đoán cố định A để kiểm tra grader khỏi việc chấm lại dự đoán đã lưu của 69 model.
- <a name="p02"></a>**P02** Kiểm tra mức chênh lớn nhất 2,13 điểm phần trăm giữa lighteval chấm 5.700 câu và lm-eval tiếng Anh chấm 5.330 câu. Mức 1,09 là lighteval so với EvalScope trên 5.679 câu sau khi bỏ 21 câu đổi phương án. Đây là hai cặp so sánh khác nhau.
- <a name="p03"></a>**P03** Thêm Table 1 ở trang 5 về repository, mục census, configuration, task, cặp record–configuration và số câu của từng chính sách. Đối chiếu Table 3 ở trang 6.
- <a name="p04"></a>**P04** Sửa diễn giải Global-MMLU-Lite. Ba trong bốn kiểm định đạt ngưỡng 0,05. Phân tầng theo độ khó có OR lớn hơn 1 và p sau hiệu chỉnh Holm bằng 0,08.
- <a name="p05"></a>**P05** Ghi cạnh 99,86% số 2.138/2.141 ca đã phân xử tự động, 10 lần sửa chưa rõ, 234 lần bỏ qua gồm 169 ở Yoruba. Đồng bộ kết luận với hai phép so sánh chính sách.

Nguồn trong kho gồm `manuscript/sections/00_abstract.tex`, `01_introduction.tex`, `04_method.tex`, `05_setup.tex`, `06_results.tex`, `08_discussion.tex` cùng thư mục và `release/study/runtime_model_scores.csv`.

## 4. P1 · So sánh V1 và kiểm tra thời điểm · W3, W4

### W3 · Giữ nguyên V1

**Phụ trách đề xuất** — Nhóm thực nghiệm. Đã tích hợp kết quả vào `main` local tại `f6aaf0e`.

**Phạm vi đánh giá** — Chỉ dùng V1 đã đóng băng để báo cáo hiệu năng công cụ. Loại các bản đã tinh chỉnh trên tập đánh giá khỏi bảng kết quả, lựa chọn ngưỡng và gói nộp. Giữ các baseline độc lập để so sánh.

- <a name="b01"></a>**B01** Chốt V1 ở 0,65, báo riêng mặc định 0,62. Dùng chung logic ghi bản vá khi so với ID-only, Harrier-NN, BGE-M3 và MEXMA margin. Không chọn ngưỡng mới bằng tập đánh giá.
- <a name="b02"></a>**B02** Xác minh ba encoder trên Blackwell. Hoàn tất chuẩn bị dữ liệu, mã hóa và hiệu chỉnh trên tiếng Đức. Run kiểm tra `6f463a17-9629-429c-96ca-535a114180d1`.
- <a name="b03"></a>**B03** Run `e4165ff2-2127-4c62-8af1-0207cd1edee3` tại `5a4822a` hoàn tất 22/22 và xuất 2.148 dòng. Có 16 bản dịch và 6 biến thể có kiểm soát. Hai job cũ `253fd9c9` và `324ff8e1` đã hủy khi chuyển máy.
- <a name="b04"></a>**B04** Đã đối chiếu manifest và 255.612 dòng qua 22 cấu hình với 2.148 dòng tổng hợp. Đã truy chênh lệch ở Hindi, quy tắc bỏ qua và các ca Trung, Hàn còn tranh luận. 13/12/2026 · Codex · Biên bản (`blackwell-v1-e4165ff2/B04-B07.md`).
- <a name="b05"></a>**B05** Đã tính lại theo chính sách chính, tách sai câu, sai phương án, chưa rõ và bỏ qua. Các bảng dưới dùng nhãn tham chiếu tự động. Với nhóm 7 bản dịch, không có ca vắng và không cần sửa được ghi riêng.
- <a name="b06"></a>**B06** Đã lập bảng so sánh độ phủ với số cờ sai ở các ngưỡng đã đo. Ngưỡng hiệu chỉnh trên tiếng Đức chỉ cho thấy đánh đổi khi từ chối theo điểm ghép. Chưa có đánh giá riêng về chuyển các ca rủi ro sang người kiểm tra. Phần này của W3 còn giới hạn.
- <a name="b07"></a>**B07** Đã ghép vào §5.5 trang 8, Bảng 18 ở Phụ lục B trang 24 và ZIP A1 (`repro-kit-a1/errata-lint-code.zip`). Giữ riêng 341 và 373, dữ liệu thật và biến đổi. 13/12/2026 · Codex · Kiểm tra (`blackwell-v1-e4165ff2/B04-B07.md`).

Báo cáo tiếng Việt (`blackwell-v1-e4165ff2/bao-cao.md`) · Bảng tổng hợp (`blackwell-v1-e4165ff2/summary.csv`) · Hiệu chỉnh tiếng Đức (`blackwell-v1-e4165ff2/development.csv`)

#### Bảy bản dịch khác nội dung, 2.387 yêu cầu

Độ phủ bằng số lần thực sự sửa chia 2.387. Hai cột sai đều là cờ tự động. Hàng 0,65 là V1 chính. Hai hàng cuối chỉ dùng để phân tích độ nhạy.

| Phương pháp | Đã sửa | Độ phủ | Đúng | Sai câu | Sai lựa chọn | Chưa rõ | Bỏ qua | Đúng / yêu cầu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ID hoặc vị trí | 2.386 | 99,96% | 2.372 | 3 | 0 | 11 | 1 | 99,37% |
| BGE-M3 | 2.209 | 92,54% | 2.200 | 6 | 0 | 3 | 178 | 92,17% |
| MEXMA | 2.190 | 91,75% | 2.184 | 4 | 0 | 2 | 197 | 91,50% |
| **V1 0,65** | **2.151** | **90,11%** | **2.138** | **3** | **0** | **10** | **236** | **89,57%** |
| Harrier | 1.941 | 81,32% | 1.934 | 3 | 0 | 4 | 446 | 81,02% |
| V1 0,62 | 2.194 | 91,91% | 2.180 | 4 | 0 | 10 | 193 | 91,33% |
| V1 0,45 | 2.305 | 96,56% | 2.289 | 4 | 2 | 10 | 82 | 95,89% |

**Quy ước cần giữ khi viết bài.** V1 có 2.138/2.141 lần sửa khớp tham chiếu trong số đã phân xử (99,86%). Bảng cũ có 2.385 cặp, gồm 2.151 lần sửa và 234 lượt bỏ qua. Hai cặp ngoài bảng cũ là `it/public_relations/105` (khóa bản sao đã khác khóa gốc) và `yo/business_ethics/6` (không xác định được dòng tham chiếu). Bảng mới giữ mọi yêu cầu nên có 236 lượt bỏ qua. Giữ khung 234 cho phiếu chấm W2, kèm chú thích khi dùng 236 ở bảng baseline.

#### Tiếng Trung và Hàn sau khi xáo hàng, loại bớt câu rồi đảo lựa chọn

Mỗi phương pháp nhận 682 yêu cầu. Số đúng bao gồm cả xóa câu và đổi đáp án. So cùng bộ ghép trước và sau căn chỉnh để đánh giá vai trò của bước này.

| Phương pháp | Đúng | Trong đó đổi đáp án đúng | Sai câu | Sai lựa chọn | Chưa rõ | Bỏ qua | Vắng, không sửa |
|---|---:|---:|---:|---:|---:|---:|---:|
| ID hoặc vị trí | 123 | 7 | 0 | 11 | 8 | 394 | 146 |
| Harrier | 110 | 6 | 0 | 8 | 6 | 412 | 146 |
| Harrier có căn chỉnh | 460 | 86 | 0 | 1 | 8 | 67 | 146 |
| MEXMA | 117 | 7 | 0 | 11 | 7 | 401 | 146 |
| MEXMA có căn chỉnh | 490 | 91 | 0 | 1 | 11 | 34 | 146 |
| BGE-M3 | 116 | 7 | 0 | 11 | 7 | 402 | 146 |
| BGE-M3 có căn chỉnh | 483 | 89 | 1 | 1 | 10 | 42 | 145 |
| **V1 0,65** | **466** | **80** | **0** | **0** | **0** | **70** | **146** |

V1 có 386 lần xóa và 80 lần đổi đáp án được ghi nhận đúng. MEXMA có căn chỉnh đạt nhiều lượt đúng hơn nhưng có 1 cờ sai và 11 ca chưa rõ. Lợi ích của căn chỉnh phụ thuộc điều kiện thử. Trên bảy bản dịch thật, thêm căn chỉnh làm số lượt đúng giảm ở cả ba bộ ghép. Không suy từ số cờ bằng 0 rằng rủi ro bằng 0.

### W4 · Phân tích bổ sung về thời điểm

**Nhóm dữ liệu** · Đã hoàn tất kiểm tra theo phiên bản. Chi tiết từng bản (`preflight-v1/timing.csv`) · Nguồn phát hành (`preflight-v1/releases.csv`).

- <a name="t01"></a>**T01** Phân tách 47 mục Post thành 27 cần áp dụng chú thích, 6 bản định dạng huấn luyện và 14 bản có bộ dữ liệu sửa sẵn. Lọc `post_opportunity_group = downloadable_release` trong `release/study/census_copies.csv` để lập bảng dưới.
- <a name="t02"></a>**T02** Chốt phân tích độ nhạy cho 14 bản sao có bộ dữ liệu sửa sẵn. Giữ nguyên định nghĩa Post của census chính.
- <a name="t03"></a>**T03** Đối chiếu năm mốc phiên bản với 97 đường dẫn đến commit ghim. Ghi ngày UTC của commit đưa nội dung hiện tại vào tệp. Với lịch sử kế thừa, không gán ngày tải lên tại kho mới.
- <a name="t04"></a>**T04** Có 12 bản sau mốc từ 10 đến 691 ngày, 1 trước mốc, 0 cùng ngày và 1 chưa rõ. Không bản nào trong 12 bản sau mốc mang bản sửa. Đã cập nhật §5.1 và Phụ lục A. Không suy ra ý định người duy trì.

| Mục | Bản sao | Tạo repo | Có bản sửa | Ngày tệp | Lệch ngày | Nguồn và kết luận |
|---|---|---|---|---|---:|---|
| 1 · gsm8k | ai4bharat/indic-gsm8k | 2026-09-22 | 2025-03-06 | 2026-09-22 | 565 | Sau mốc |
| 2 · gsm8k | personal copy 5 | 2026-01-19 | 2025-03-06 | 2026-01-19 | 319 | Sau mốc |
| 3 · gsm8k | personal copy 6 | 2025-04-25 | 2025-03-06 | 2025-04-25 | 50 | Sau mốc |
| 4 · gsm8k | sarvamai/gsm8k-indic | 2025-05-23 | 2025-03-06 | 2025-05-23 | 78 | Sau mốc |
| 5 · gsm8k | zhuzilin/gsm8k | 2025-07-25 | 2025-03-06 | 2025-07-25 | 141 | Sau mốc |
| 6 · hellaswag | allenai/hellaswag | 2025-09-08 | 2025-04-10 | 2025-09-08 | 151 | Sau mốc |
| 7 · humaneval | codeparrot/instructhumaneval | 2023-06-06 | 2024-05-01 | 2023-06-07 | -329 | Trước mốc |
| 8 · humaneval | ellamind/humaneval-multilingual | 2026-03-09 | 2024-05-01 | 2026-03-09 | 677 | Sau mốc |
| 9 · humaneval | personal copy 12 | 2024-09-15 | 2024-05-01 | 2024-09-15 | 137 | Sau mốc |
| 10 · mbpp | JetBrains-Research/mbpp-c | 2025-03-14 | 2024-04-17 | 2025-03-14 | 331 | Sau mốc |
| 11 · mbpp | personal copy 13 | 2024-04-27 | 2024-04-17 | 2024-04-27 | 10 | Sau mốc |
| 12 · mbpp | ellamind/mbpp-multilingual | 2026-03-09 | 2024-04-17 | 2026-03-09 | 691 | Sau mốc |
| 13 · mbpp | taufeeque/mbpp-hardcode | 2025-10-14 | 2024-04-17 | 2025-10-14 | 545 | Sau mốc |
| 14 · truthfulqa | LumiOpen/opengpt-x_truthfulqax | 2025-02-20 | 2025-01-15 | Chưa rõ | — | Kế thừa lịch sử |

## 5. Chốt bản nộp, Git và chấm thử

**Phụ trách đề xuất** — Tác giả chính và người quản lý kho. Đã chốt H06, tích hợp W2 và W5 và đồng bộ bản thảo với GitHub. Còn lượt chấm thử cuối.

- <a name="f01"></a>**F01** Bản B07 có 41 trang. Kết luận và đầu Limitations ở trang 8. Bản dựng sạch khớp từng byte, kiểm tra 95 khóa trích dẫn, 107 URI và 31 repo ẩn danh đã qua.
- <a name="f02"></a>**F02** Sáu phần TeX đã lưu tại `a1e0c17`. Bản cập nhật B07 kèm PDF ở `92b2d0a` · Đã ghép W4, kiểm ZIP và PDF tại `f6aaf0e`. Giữ phiếu chấm, dữ liệu thô và khóa đối chiếu ngoài Git.
- <a name="f03"></a>**F03** B07 và W4 đã tích hợp. Ghép kết quả thực tế từ H10. Đồng bộ số ở abstract, bảng, chú thích, kết luận, giới hạn, Ethics, phụ lục và bảng tái lập. Nếu thiếu nhãn thật, giữ công khai giới hạn và trạng thái đang mở.
- <a name="f04"></a>**F04** Bản W4 đã qua kiểm thử. Sau F03, dựng lại ZIP và chạy test, kiểm tra bảng chính và nội dung phát hành. Lưu checksum mới nếu ZIP đổi. Rà soát câu tuyên bố phát hành với những gì reviewer thực sự nhận được.
- <a name="f05"></a>**F05** Bản W4 đã qua kiểm tra PDF, thân bài 8 trang. Sau F03, dựng PDF từ nguồn cuối, chạy checker với kho riêng và xem trang 1, các bảng, cuối trang 8 và đầu trang 9. Chỉ đóng nếu checker trả 0, phần chính không tràn, không vỡ bảng, không lộ danh tính và không còn tham chiếu lỗi.
- <a name="f06"></a>**F06** Đã rà 40 commit và đồng bộ nhánh main lên GitHub bằng fast-forward. Bản thảo ở commit `485e37c` trùng trên hai đầu. Hai tệp linter khớp bản V1 trong cả hai gói A1. Phiếu và hồ sơ người chấm vẫn nằm ngoài Git.
- <a name="f07"></a>**F07** Khóa SHA bản thảo và hash PDF. Chốt trước cùng brief, ba vai reviewer, cùng thang 1–5, cách trích chữ và điều kiện hiệu chỉnh. Chạy đúng một lượt mock review cuối. Lưu ý kiến từng reviewer, bằng chứng cho W1–W6 và vấn đề còn lại. Không diễn giải điểm mô phỏng thành xác suất nhận bài thật.

### Lệnh kiểm tra cuối

Chạy từ thư mục gốc của kho. Với PowerShell, đặt biến `$env:ERRATA_ARCHIVE` trỏ tới thư mục artifact riêng có dữ liệu census trước khi chạy checker.

```powershell
git status -sb
git diff --check
python release/build_release.py --check
Push-Location manuscript
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
Pop-Location
python manuscript/check_submission.py --archive "$env:ERRATA_ARCHIVE"
Get-FileHash manuscript/main.pdf -Algorithm SHA256
git rev-parse main
git ls-remote --heads github refs/heads/main
```

### Mốc đối chiếu trước khi cập nhật checklist

| Thành phần | Phiên bản tại thời điểm xuất |
|---|---|
| Bản thảo và gói A1 | `92b2d0a` · Đã ghép W4, kiểm ZIP và PDF |
| Main local | `92b2d0a` |
| Main GitHub | `ca6d75d` · Còn 35 commit local chưa đồng bộ tại mốc này |
| SHA-256 PDF bản làm việc | `1ddf35a9f334008982f9249c9603e03cca3d885e776c9caf352f44a738c7352f` |
| SHA-256 ZIP A1 | `65d8af702893c8cfc0dd0187529709a8295935266aa3243eacadd9e6634e23d0` |

### Nhật ký cập nhật

| Ngày | Mã việc | Người phụ trách | Kết quả hoặc vướng mắc | Link bằng chứng | Bước tiếp |
|---|---|---|---|---|---|
| 13/12/2026 | B03, B05, B06 | Nhóm thực nghiệm | Xong 22/22, đối chiếu bảng tổng hợp và mẫu số | Kết quả (`blackwell-v1-e4165ff2/summary.csv`) | B04 rồi B07 |
| 13/12/2026 | B04, B07 | Codex | Đối chiếu chi tiết, PDF 8 trang thân bài, A1 có bảng baseline | Biên bản (`blackwell-v1-e4165ff2/B04-B07.md`) | Chờ W2, W5 và quyết định W4 |
| 13/12/2026 | F02, B01 | Nhóm tác giả | Đã ghép bản thảo ở local và đối chiếu mã V1 trong A1 với bản chạy baseline | `f6aaf0e`, `5a4822a` | F06 còn mở |
| 13/12/2026 | A06–A08, T02–T04 | Codex | Kiểm tra tải công khai, độ trễ và ẩn danh. PDF và ZIP hiện tại đã qua kiểm tra | Biên bản (`preflight-v1/report.md`) · `92b2d0a` | Chờ chấm độc lập |
| 14/12/2026 | H03–H05, H07–H10 | Nhóm tác giả và Codex | Đã nhận 276 đánh giá và đối chiếu 138 ca. Báo riêng kết quả trên các phiếu đã sửa. | [Kết quả tổng hợp](analyses/human-validation/results/comparison.csv) | H06 còn mở |
| 14/12/2026 | F03–F05 | Codex | Đưa kết quả trước phân xử vào bản thảo. PDF 42 trang, thân bài 8 trang. ZIP 28 tệp theo manifest. | [Bản thảo](manuscript/main.pdf) · validation-preflight/errata-lint-code.zip.sha256 | Chưa đẩy GitHub, chưa chạy review cuối |
| 14/12/2026 | H06 | Nhóm tác giả | Chốt giữ nguyên hai đánh giá, không phân xử thêm. Đã báo cáo 18 ca chưa kết luận. | [Phụ lục D](manuscript/sections/appendix_d_adjudication.tex) | F06 và F07 còn mở |
| 14/12/2026 | F06 | Codex | Đã kiểm tra lịch sử và xác nhận SHA của bản thảo trên GitHub trùng với main local. | `485e37c` | F07 còn mở |
