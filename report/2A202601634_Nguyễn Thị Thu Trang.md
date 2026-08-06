# Báo cáo vai trò cá nhân - Day 10: Data Pipeline & Data Observability

## 1. Thông tin cá nhân

| Thông tin | Nội dung |
|---|---|
| Họ và tên | Nguyễn Thị Thu Trang |
| MSSV | 2A202601634 |
| Khóa/Lớp | K4 |
| Tên nhóm | A36 |
| Vai trò chính | Corruption & integration owner (corruption, orchestration, release, demo) |
| Branch | `role-1-phase2`, `role-2-phase2` |
| Repository | K4_Day10_Data-Pipeline-Data-Observability-A36 |
| Ngày hoàn thành phần việc | 2026-08-06 |

## 2. Vai trò và phạm vi công việc

### Phần việc sở hữu

| Module/deliverable | File/hàm phụ trách | Input | Output bàn giao | Trạng thái |
|---|---|---|---|---|
| Corruption có kiểm soát | `src/ingestion/corruption.py`: `corrupt_clean_dataframe` | Baseline clean dataframe | Corrupted clean artifacts + `corruption_log.json` | Hoàn thành |
| Baseline orchestration | `src/pipelines/phase1.py`: `main`, `_load_or_fetch_records`, `_prepare_test_set` | Raw records/clean/`Settings` | Baseline artifacts + report | Hoàn thành |
| Corruption flow | `src/pipelines/corruption_flow.py`: `main`, `_require_artifacts`, `_save_dataframe` | Baseline artifacts + raw snapshot | corrupted/repaired metrics, comparison report | Hoàn thành |
| Entrypoints | `script/run_phase1.py`, `script/run_corruption_flow.py` | - | Lệnh chạy hai phase | Hoàn thành |
| Settings/paths | `src/core/config.py` (đọc và giữ contract paths) | `.env` | `Settings`/`Paths` | Hoàn thành |
| Integration tests | `tests/test_phase1.py`, `tests/test_corruption.py` | - | 3 tests trực tiếp pass | Hoàn thành |

### Việc hỗ trợ ngoài phạm vi chính

| Hoạt động | Thành viên/module được hỗ trợ | Kết quả |
|---|---|---|
| Review artifact paths | Cả nhóm | Đảm bảo baseline/corrupted/repaired dùng paths riêng, không ghi đè |
| Evidence cho comparison | Observability owner | Dùng cùng test set + metrics thật để sinh report so sánh |

## 3. Kết quả theo vai trò

| Nhiệm vụ | File/hàm/artifact | Kết quả bàn giao | Cách xác minh |
|---|---|---|---|
| Baseline end-to-end | `phase1.py`, `script/run_phase1.py` | raw -> clean -> index -> test set -> evaluate -> quality/freshness -> report | `data/results/baseline_metrics.json`, `data/reports/phase1_report.md` |
| Corruption -> repair -> compare | `corruption_flow.py`, `script/run_corruption_flow.py` | corrupt -> rebuild -> evaluate -> quality -> repair -> evaluate -> compare | `data/results/corruption_log.json`, `data/results/corrupted_metrics.json`, `data/results/repaired_metrics.json`, `data/reports/corruption_report.md` |
| Guard chạy lại | `_prepare_test_set`, `_require_artifacts` | Không refresh source giữa chừng; không chạy phase 2 khi thiếu baseline | Test phase1 (mocked) và flow thật |
| Integration tests | `tests/test_phase1.py`, `tests/test_corruption.py` | Verify thứ tự gọi module | `python -m pytest tests -q` |

## 4. Giải thích phần kỹ thuật đã thực hiện

### Vấn đề cần giải quyết

Cần ghép các module độc lập (ingestion, cleaning, index, test set, metrics, quality, reporting) thành hai flow chạy được end-to-end, tái lập được và không ghi đè baseline. Phase 2 chỉ chạy khi phase 1 đã tạo đủ artifact.

### Cách triển khai

`phase1.main` dùng snapshot raw có sẵn (trừ khi `REFRESH_SOURCE=1`), clean, build index `papers-baseline`, chuẩn bị test set (tạo mới nếu chưa có, ngược lại validate mọi `ground_truth_doc_ids` thuộc clean set), evaluate, chạy quality/freshness rồi viết report. `source_summary` ghi cleaning stats và collection name để report đối chiếu được.

`corruption_flow.main` yêu cầu đủ baseline artifacts, corrupt baseline clean -> `papers-clean_corrupted` + `corruption_log.json`, rebuild `papers-corrupted`, evaluate bằng cùng test set, chạy quality/freshness riêng; sau đó repair bằng cách nạp lại raw snapshot và chạy lại cleaning (không sửa tay), rebuild `papers-repaired`, evaluate, rồi sinh comparison report từ metrics thật.

### Input, output và contract

| Thành phần | Mô tả |
|---|---|
| Input phase 1 | Raw records snapshot (hoặc fetch khi `REFRESH_SOURCE`), `Settings` |
| Output phase 1 | `data/clean/`, `data/embeddings/`, `data/eval/`, `data/results/baseline_*`, `data/quality/`, `data/reports/phase1_report.md` |
| Input phase 2 | Baseline artifacts + `data/raw/crossref_records.json` |
| Output phase 2 | `papers_clean_corrupted.*`, `papers_clean_repaired.*`, corrupted/repaired metrics + answers, `corruption_log.json`, `corruption_report.md` |
| Điều kiện lỗi | Thiếu artifact phase 1; cleaning ra dataframe rỗng; test set trỏ ID ngoài clean set |

### Cách xác minh

```powershell
python -m pytest tests -q
python script/run_phase1.py
python script/run_corruption_flow.py
```

- Kết quả thực tế: 31 tests pass; baseline metrics 1.0/1.0/1.0/5; corrupted 0.6250/0.5104/0.5000/3.0833; repaired quay về 1.0/1.0/1.0/5; report khớp artifact.

## 5. Một quyết định kỹ thuật quan trọng

- **Bối cảnh:** phase 1 có thể vô tình fetch lại source hoặc làm mất tính công bằng khi so sánh.
- **Phương án đã chọn:** dùng snapshot raw theo mặc định; test set chỉ tạo lại khi `REFRESH_TEST_SET=1` hoặc chưa tồn tại; phase 2 `_require_artifacts` chặn nếu thiếu baseline.
- **Lý do:** giữ baseline tái lập và ba trạng thái so sánh trên cùng dữ liệu/cấu hình.
- **Bằng chứng:** `test_phase1.py` (mocked, verify thứ tự gọi) và flow thật tạo đúng artifact.

## 6. Một lỗi hoặc blocker đã xử lý

- **Triệu chứng:** chạy corruption flow khi baseline chưa đủ artifact hoặc khi test set trỏ tới ID không còn trong clean data.
- **Cách xử lý:** `_require_artifacts` liệt kê đủ file bắt buộc; `_prepare_test_set` validate mọi `ground_truth_doc_ids` và hướng dẫn set `REFRESH_TEST_SET=1` nếu cần dựng lại.
- **Cách xác minh:** flow thật pass; test mô phỏng thứ tự gọi đúng raw -> clean -> index -> test_set -> evaluate -> quality -> freshness -> report.
- **Điều học được:** integration phải chặn lỗi bằng guard dựa trên artifact, không phụ thuộc thứ tự thủ công.

## 7. Hiểu biết về luồng end-to-end

1. Phase 1: raw -> clean -> index -> test set -> evaluate -> quality/freshness -> report.
2. Metric RAG (hit rate, token F1, judge) phản ánh chất lượng retrieval/answer.
3. Phase 2: corrupt -> rebuild -> re-evaluate -> repair từ raw -> re-evaluate -> compare.
4. Cùng test set + cấu hình cho cả ba trạng thái để delta có nghĩa.
5. Repair phải từ nguồn raw tin cậy, không vá kết quả.

## 8. Phân tích kết quả hiện có

| Metric | Baseline | Corrupted | Repaired |
|---|---|---|---:|
| `retrieval_hit_rate` | 1.0 | 0.6250 | 1.0 |
| `mean_token_f1` | 1.0 | 0.5104 | 1.0 |
| `judge_accuracy` | 1.0 | 0.5000 | 1.0 |
| `mean_judge_score` | 5 | 3.0833 | 5 |

Hai phase chạy end-to-end; baseline không bị ghi đè; corrupted/repaired dùng path riêng. Agent demo (`script/run_agent_demo.py`) đã chạy tạo `data/results/agent_demo_answers.json`.

## 9. Điều học được và hướng cải thiện

1. Guard dựa trên artifact giúp pipeline không chạy sai thứ tự.
2. Snapshot raw theo mặc định giữ baseline tái lập và comparison công bằng.
3. Evidence phải khớp artifact thật, không chỉ exit code 0.

Nếu có thêm thời gian, tôi sẽ thêm CLI option để chọn provider/refresh và script tổng hợp chạy cả hai phase.

## 10. Cam kết của thành viên

- [x] Nội dung báo cáo phản ánh đúng phần việc và mức hiểu của tôi.
- [x] Tôi có thể giải thích luồng end-to-end, không chỉ module mình phụ trách.
- [x] Mọi kết luận về kết quả đều có artifact hoặc metric để đối chiếu.
- [x] Tôi không ghi "đã chạy thành công" cho phần chưa được kiểm chứng.
- [x] Báo cáo không chứa `.env`, API key, token hoặc secret.
- [x] Báo cáo này không phải bản sao nguyên văn của báo cáo nhóm hoặc báo cáo thành viên khác.

**Họ và tên:** Nguyễn Thị Thu Trang
**Ngày xác nhận:** 2026-08-06
