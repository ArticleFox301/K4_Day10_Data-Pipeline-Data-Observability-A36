# Báo cáo vai trò cá nhân - Day 10: Data Pipeline & Data Observability

## 1. Thông tin cá nhân

| Thông tin | Nội dung |
|---|---|
| Họ và tên | Nguyễn Trung Đức |
| MSSV | 2A202601750 |
| Khóa/Lớp | K4 |
| Tên nhóm | A36 |
| Vai trò chính | Observability & reporting (quality, freshness, evidence, reports) |
| Branch | `role-1-phase2`, `role-2-phase2` |
| Repository | K4_Day10_Data-Pipeline-Data-Observability-A36 |
| Ngày hoàn thành phần việc | 2026-08-06 |

## 2. Vai trò và phạm vi công việc

### Phần việc sở hữu

| Module/deliverable | File/hàm phụ trách | Input | Output bàn giao | Trạng thái |
|---|---|---|---|---|
| Data quality checks | `src/observability/quality.py`: `run_data_quality_checks` | Cleaned/corrupted/repaired dataframe + `Settings` | `data/quality/{baseline,corrupted,repaired}_quality_report.json` | Hoàn thành |
| Freshness report | `src/observability/quality.py`: `build_freshness_report` | Cleaned dataframe + `Settings` | `data/quality/freshness_report.json` + corrupted/repaired freshness | Hoàn thành |
| Phase 1 report | `src/observability/reporting.py`: `generate_phase1_report` | source summary, metrics, quality, freshness | `data/reports/phase1_report.md` | Hoàn thành |
| Corruption comparison report | `src/observability/reporting.py`: `generate_corruption_report` | metrics/quality/freshness ba trạng thái | `data/reports/corruption_report.md` | Hoàn thành |
| Evidence contract | `report/quality_freshness_evidence.md` | Định nghĩa artifact và signals bắt buộc | Danh sách artifact + tiêu chí | Hoàn thành |
| Tests | `tests/test_quality.py`, `tests/test_reporting.py` | - | 3 tests trực tiếp pass | Hoàn thành |

### Việc hỗ trợ ngoài phạm vi chính

| Hoạt động | Thành viên/module được hỗ trợ | Kết quả |
|---|---|---|
| Run-config metadata | RAG & agent owner | Yêu cầu manifest ghi test set hash/top_k/model để so sánh hợp lệ |

## 3. Kết quả theo vai trò

| Nhiệm vụ | File/hàm/artifact | Kết quả bàn giao | Cách xác minh |
|---|---|---|---|
| Quality checks baseline | `baseline_quality_report.json` | 10/10 checks pass, 24 rows | Đọc JSON + report markdown |
| Quality checks corrupted | `corrupted_quality_report.json` | 5/10 pass (missing summary, duplicate, stale) | Đối chiếu corruption log |
| Quality checks repaired | `repaired_quality_report.json` | 10/10 pass, 24 rows | So sánh baseline |
| Freshness ba trạng thái | `data/quality/*freshness*.json` | baseline/repaired FRESH, corrupted 3 dòng stale | `stale_rows`, `is_fresh` |
| Phase 1 report | `data/reports/phase1_report.md` | Khớp metrics/quality/freshness | Đối chiếu các JSON gốc |
| Comparison report | `data/reports/corruption_report.md` | Delta/recovery các metric | So sánh ba metrics JSON |

## 4. Giải thích phần kỹ thuật đã thực hiện

### Vấn đề cần giải quyết

Cần bằng chứng đo được rằng dữ liệu xấu làm RAG kém đi và repair phục hồi được. Không dùng ngày hiện tại giả định làm freshness; mọi kết luận phải đối chiếu được với JSON/CSV thật.

### Cách triển khai

`run_data_quality_checks` thực hiện 10 check chia theo dimension: volume (row_count), completeness (paper_id/title/summary null), uniqueness (paper_id unique, duplicate row), validity (summary ngắn, age_days invalid), freshness (stale_row_count theo `age_days > threshold`). Kết quả JSON gồm từng check (name, dimension, value, expectation, passed) và tổng `passed`, `checks_passed/total`. Với corrupted data, các check missing/duplicate/stale fail đúng như corruption log mô tả.

`build_freshness_report` dùng `published` làm source timestamp và `age_days` cho stale check (threshold 180), ghi latest/oldest published, stale rows, invalid rows, ratio và `is_fresh`. Baseline/repaired FRESH; corrupted có 3 dòng stale do lùi ngày 730.

`generate_phase1_report` và `generate_corruption_report` viết Markdown từ artifact thật: bảng metric, bảng quality checks, freshness evidence, và comparison có delta corruption (corrupted - baseline) và recovery (repaired - corrupted).

### Input, output và contract

| Thành phần | Mô tả |
|---|---|
| Input quality | Dataframe có `paper_id`, `title`, `summary`, `age_days` + `Settings.freshness_threshold_days` |
| Output quality | `data/quality/{report_name}_quality_report.json` |
| Input freshness | `published` + `age_days` |
| Output freshness | `data/quality/*_freshness_report.json` |
| Input reports | source summary, metrics dict, quality dict, freshness dict |
| Output reports | `data/reports/phase1_report.md`, `corruption_report.md` |

### Cách xác minh

```powershell
python -m pytest tests/test_quality.py tests/test_reporting.py -q
```

- Kết quả thực tế: baseline 10/10, corrupted 5/10, repaired 10/10; freshness baseline/repaired FRESH, corrupted stale; hai report markdown khớp JSON gốc.

## 5. Một quyết định kỹ thuật quan trọng

- **Bối cảnh:** `DataFrame.duplicated` không hash được cột list (`authors`, `categories`) nên duplicate_row_count có thể lỗi.
- **Phương án đã chọn:** normalize nested container qua `_hashable` (tuple đệ quy, dict thành tuple sắp xếp) trước khi so sánh toàn hàng.
- **Lý do:** giữ check duplicate_row_count hoạt động đúng trên schema có list, không cần đổi clean schema.
- **Bằng chứng:** `test_quality.py` pass; corrupted duplicate_rows fail đúng như corruption log.

## 6. Một lỗi hoặc blocker đã xử lý

- **Triệu chứng:** các check dễ bị hard-code kết quả pass hoặc dùng giả định ngày không thật.
- **Cách xử lý:** mọi check tính từ chính dataframe (age_days từ published, threshold từ Settings); JSON report lưu value/expectation thật, không ghi pass cứng.
- **Cách xác minh:** `test_quality.py` kiểm tra cả trường hợp pass và fail dựa trên dữ liệu đầu vào.
- **Điều học được:** quality/reporting phải lấy evidence từ artifact, không từ mong muốn kết quả.

## 7. Hiểu biết về luồng end-to-end

1. Cleaning tạo clean data và `age_days`; observability đo quality/freshness từ đó.
2. Baseline report kết hợp source summary, metrics RAG, quality và freshness.
3. Corruption làm hỏng data -> quality fail và stale; so sánh với baseline.
4. Repair chạy lại cleaning từ raw -> quality/freshness phục hồi -> comparison report thể hiện delta.
5. Mọi báo cáo đối chiếu được với JSON gốc trong `data/quality/`, `data/results/`, `data/clean/`.

## 8. Phân tích kết quả hiện có

| Metric/signal | Baseline | Corrupted | Repaired |
|---|---|---|---:|
| Quality checks | 10/10 | 5/10 | 10/10 |
| Rows | 24 | 23 | 24 |
| Stale rows | 0 | 3 | 0 |
| Freshness | FRESH | stale | FRESH |
| Report khớp artifact | có | có | có |

## 9. Điều học được và hướng cải thiện

1. Quality signals (missing, duplicate, stale) khớp với corruption log nên kết luận nhân quả có căn cứ.
2. Freshness phải dựa trên source timestamp thật, không phải file mtime hay ngày giả định.
3. Report là sản phẩm cuối; chỉ điền số liệu thật đo được từ artifact.

Nếu có thêm thời gian, tôi sẽ thêm visualization (biểu đồ delta metric) và khoảng tin cậy bootstrap cho metrics.

## 10. Cam kết của thành viên

- [x] Nội dung báo cáo phản ánh đúng phần việc và mức hiểu của tôi.
- [x] Tôi có thể giải thích luồng end-to-end, không chỉ module mình phụ trách.
- [x] Mọi kết luận về kết quả đều có artifact hoặc metric để đối chiếu.
- [x] Tôi không ghi "đã chạy thành công" cho phần chưa được kiểm chứng.
- [x] Báo cáo không chứa `.env`, API key, token hoặc secret.
- [x] Báo cáo này không phải bản sao nguyên văn của báo cáo nhóm hoặc báo cáo thành viên khác.

**Họ và tên:** Nguyễn Trung Đức
**Ngày xác nhận:** 2026-08-06
