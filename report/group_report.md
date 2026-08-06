# Group Report — Day 10: Data Pipeline & Data Observability

## 1. Thông tin bài nộp

| Thông tin   | Nội dung |
| ------------ | --------- |
| Khóa/Lớp   | K4 |
| Tên nhóm   | A36 |
| Repository   | K4_Day10_Data-Pipeline-Data-Observability-A36 |
| Ngày cập nhật | 2026-08-06 |

### Thành viên và phân công

| STT | Họ và tên | MSSV | Vai trò chính | Module/deliverable sở hữu |
| --: | --- | --- | --- | --- |
| 1 | Trần Thế Ninh | 2A202602001 | RAG & agent owner + evaluation set | `src/retrieval/`, `src/evaluation/testset.py`, `metrics.py`, `script/run_agent_demo.py`, `data/embeddings/`, `data/eval/` |
| 2 | Trần Lương Hoàng Anh | 2A202601572 | Data foundation & recovery | `src/ingestion/crossref.py`, `cleaning.py`, `corruption.py`, `data/raw/`, `data/clean/` |
| 3 | Nguyễn Trung Đức | 2A202601750 | Observability & reporting | `src/observability/quality.py`, `reporting.py`, `data/quality/`, `data/reports/` |
| 4 | Nguyễn Thị Thu Trang | 2A202601634 | Pipeline integrator & release | `src/pipelines/phase1.py`, `corruption_flow.py`, `script/run_phase1.py`, `run_corruption_flow.py`, tests tích hợp |

## 2. Tóm tắt kết quả

Nhóm đã hoàn thành toàn bộ vòng đời dữ liệu theo lab. Pipeline lấy 24 paper từ Crossref REST API (query "agentic retrieval augmented generation large language model", filter publication trong 180 ngày và có abstract), lưu raw response trước khi parse, clean thành 24 records với 24 `paper_id` unique (DOI lowercase), tạo `text_for_embedding` và `age_days`. Baseline đã chạy end-to-end: index `papers-baseline` (MiniLM all-MiniLM-L6-v2, ChromaDB cosine, top-k 4), test set 72 câu hỏi (summary, authors, date) từ chính cleaned data, evaluator sinh `baseline_metrics.json` và answers. Baseline đạt retrieval_hit_rate=1.0, mean_token_f1=1.0, judge_accuracy=1.0, mean_judge_score=5. Data quality baseline pass 10/10 checks, freshness FRESH (age_days 5–175, ngưỡng 180).

Corruption flow tạo dữ liệu lỗi có chủ đích (drop 3 record mới nhất, blank summary 3, inject noise 3, truncate title 3, lùi ngày 730 ngày 3, duplicate 2) và đo được tác động: retrieval_hit_rate giảm 0.875, mean_token_f1 0.7674, judge_accuracy 0.7639; quality chỉ pass 5/10, có 3 dòng stale. Repair bằng cách chạy lại cleaning từ raw snapshot đã khôi phục gần như hoàn toàn: metrics quay về 1.0/1.0/1.0, quality 10/10, freshness FRESH. Corruption ảnh hưởng rõ nhất là drop_latest_records và blank_summary (gây retrieval miss và answer rỗng). Agent demo đã chạy thành công với `gemini-3.1-flash-lite`, ghi 3 câu trả lời có nguồn vào `data/results/agent_demo_answers.json`. Ragas chưa bật (cần `RUN_RAGAS=1`). Toàn bộ mã và artifact đã hoàn tất, 24 automated tests pass.

## 3. Kiến trúc và luồng dữ liệu

### Luồng end-to-end

```text
Crossref API
    -> raw response/raw records
    -> cleaning và data modeling
    -> embedding + ChromaDB index
    -> evaluation baseline
    -> quality/freshness reports
    -> corruption
    -> re-index và re-evaluate
    -> repair từ dữ liệu nguồn
    -> comparison report
```

### Trách nhiệm của từng khối

| Khối             | Input          | Xử lý chính             | Output/artifact          | Owner          |
| ----------------- | -------------- | -------------------------- | ------------------------ | -------------- |
| Ingestion         | Crossref `/works` | Fetch có retry/backoff, lưu raw trước parse, map thành `PaperRecord` | `data/raw/crossref_response.json`, `data/raw/crossref_records.json` | Trần Lương Hoàng Anh |
| Cleaning          | `list[PaperRecord]` | Normalize text/list/date, validate required, dedupe DOI, helper fields | `data/clean/papers_clean.{csv,json}` | Trần Lương Hoàng Anh |
| Embedding/index   | clean dataframe | MiniLM + Chroma collection, manifest portable + run metadata | `data/embeddings/*.json`, `data/chroma/` | Trần Thế Ninh |
| Evaluation        | index + clean data | Test set từ `paper_id`, answers + metrics | `data/eval/test_set.json`, `data/results/*_metrics.json`, `*_answers.json` | Trần Thế Ninh |
| Observability     | clean dataset | Quality checks + freshness | `data/quality/*.json` | Nguyễn Trung Đức |
| Reporting         | metrics/quality/freshness | Phase1 + comparison report | `data/reports/*.md` | Nguyễn Trung Đức |
| Corruption/repair | baseline clean + raw snapshot | 6 loại lỗi có log; repair từ raw | `data/results/corruption_log.json`, `data/clean/papers_clean_corrupted.*`, `papers_clean_repaired.*` | Trần Lương Hoàng Anh |
| Orchestration     | settings + các module | `phase1.py`, `corruption_flow.py`, scripts | `data/results/`, `data/reports/` | Nguyễn Thị Thu Trang |

## 4. Cách tái hiện kết quả

### Cấu hình không chứa secret

| Biến/cấu hình             | Giá trị sử dụng |
| ---------------------------- | ------------------- |
| `LLM_PROVIDER`             | `gemini` |
| `LLM_MODEL`                | `gemini-3.1-flash-lite` (agent demo); baseline judge chạy bằng `gemini-2.5-flash` |
| Embedding model              | `sentence-transformers/all-MiniLM-L6-v2` |
| Số lượng Crossref records | 24 raw, 24 clean |
| Retrieval `top_k`           | 4 |
| Freshness threshold          | 180 ngày |
| Collection names             | `papers-baseline`, `papers-corrupted`, `papers-repaired` |
| Random seed, nếu có        | Không cần: corruption deterministic theo thứ tự cố định |

Không dán nội dung API key hoặc file `.env` vào báo cáo. `.env` và `data/chroma/` nằm trong `.gitignore`.

### Lệnh cài đặt

```bash
uv sync
```

Hoặc:

```bash
python -m pip install -e .
```

### Lệnh chạy

Baseline:

```bash
uv run python script/run_phase1.py
```

Corruption flow (chạy sau khi baseline đủ artifact):

```bash
uv run python script/run_corruption_flow.py
```

Agent demo (cần LLM key hợp lệ):

```bash
uv run python script/run_agent_demo.py
```

### Kết quả tái hiện

| Lệnh             | Trạng thái                                    | Thời điểm chạy gần nhất | Bằng chứng                         |
| ----------------- | ----------------------------------------------- | ----------------------------- | ------------------------------------ |
| Baseline pipeline | Hoàn thành end-to-end | 2026-08-06 | `data/raw/`, `data/clean/`, `data/eval/`, `data/results/baseline_metrics.json` |
| Corruption flow   | Hoàn thành end-to-end | 2026-08-06 | `data/results/corruption_log.json`, corrupted/repaired metrics + answers, `data/reports/corruption_report.md` |
| Agent demo        | Hoàn thành | 2026-08-06 | `data/results/agent_demo_answers.json` (3 câu trả lời agent, model `gemini-3.1-flash-lite`) |

## 5. Ingestion, cleaning và data contract

### Nguồn dữ liệu

| Thuộc tính                | Giá trị                             |
| --------------------------- | ------------------------------------- |
| Source                      | Crossref REST API: `https://api.crossref.org/works` |
| Query/filter                | Query: `agentic retrieval augmented generation large language model`; filter: publication trong 180 ngày và có abstract |
| Thời điểm lấy dữ liệu | 2026-08-06 |
| Số record nhận được    | 24 raw, 24 clean |
| Cơ chế retry/backoff      | Tối đa 4 retry, exponential backoff, tôn trọng `Retry-After`; xử lý 429/500/502/503/504 |

### Raw và clean schema

| Trường        | Kiểu dữ liệu | Bắt buộc?  | Ý nghĩa   | Xử lý khi thiếu/sai |
| --------------- | --------------- | ------------ | ----------- | ---------------------- |
| `paper_id` | string | Có | Stable document ID từ DOI lowercase | Thiếu thì loại; dedupe theo ID |
| `title` | string | Có | Tiêu đề đã normalize | Thiếu/rỗng thì loại |
| `summary` | string | Có | Abstract đã bỏ HTML/JATS | Thiếu/rỗng thì loại |
| `authors`, `categories` | list[string] | Không | Tác giả và chủ đề | Trim, bỏ rỗng/trùng, giữ thứ tự |
| `published`, `updated` | ISO date/datetime | Published có | Publication/freshness timestamps | Parse UTC; published lỗi thì loại, updated lỗi fallback published |
| `age_days` | integer | Có | Số ngày từ published đến run date | Clamp tối thiểu 0 |
| `text_for_embedding` | string | Có | Nội dung dùng tạo embedding | Ghép title, summary và authors/categories nếu có |

### Quy tắc cleaning

| Quy tắc                                 | Quality dimension liên quan | Số record bị tác động | Cách xác minh      |
| ---------------------------------------- | ---------------------------- | -------------------------: | -------------------- |
| Loại record thiếu ID/title/summary | Completeness | 0 | Cleaning stats và clean artifact |
| Loại record có published không parse được | Validity | 0 | Cleaning stats và test invalid date |
| Dedupe theo DOI, ưu tiên summary dài/updated mới | Uniqueness | 0 | 24/24 clean IDs unique |
| Normalize authors/categories, bỏ phần tử rỗng/trùng | Consistency | Áp dụng toàn bộ 24 records | Unit test và clean artifact |

Document ID là DOI sau khi trim/lowercase và được giữ nguyên từ raw qua clean/index metadata. `text_for_embedding` ghép các section `Title`, `Summary`, `Authors`, `Categories`, không thêm URL hoặc `age_days` để tránh noise. `age_days` là số ngày giữa run date UTC và published UTC, clamp tối thiểu bằng 0 (thực tế 5–175).

## 6. Evaluation setup

| Thành phần                             | Cấu hình thực tế          |
| ---------------------------------------- | ----------------------------- |
| Số câu hỏi                            | 72 (24 summary + 24 authors + 24 date) |
| Các `question_type`                    | summary, authors, date (categories trống vì Crossref không trả subject) |
| Ground-truth document ID                 | DOI lowercase từ clean `paper_id`; đều tồn tại trong index |
| Embedding model                          | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector store/collection                  | ChromaDB, `papers-baseline` / `papers-corrupted` / `papers-repaired` |
| Retrieval `top_k`                       | 4 |
| LLM provider/model                       | Gemini / `gemini-2.5-flash` (baseline judge); agent demo `gemini-3.1-flash-lite` |
| Test set dùng chung cho ba trạng thái | `data/eval/test_set.json`; sha256 `6198fd1bf39c…` ghi trong manifest |

Test set được giữ nguyên khi đánh giá baseline, corrupted và repaired để mọi thay đổi metric phản ánh thay đổi dữ liệu/index thay vì thay đổi độ khó hoặc ground truth của câu hỏi. `ground_truth_doc_ids` lấy thẳng từ `paper_id` clean, không tự bịa ID.

## 7. Kết quả baseline

### Artifact checklist

| Artifact                 | Đường dẫn thực tế                | Trạng thái | Ghi chú   |
| ------------------------ | -------------------------------------- | ------------ | ---------- |
| Raw response/records     | `data/raw/`                          | Có | Response và 24 parsed records |
| Cleaned dataset          | `data/clean/`                        | Có | CSV/JSON, 24 records và 24 unique IDs |
| Embedding manifest/index | `data/embeddings/`                   | Có | 3 manifest tương ứng 3 trạng thái; Chroma build được |
| Evaluation set           | `data/eval/`                         | Có | `test_set.json` 72 samples |
| Baseline metrics         | `data/results/baseline_metrics.json` | Có | Baseline 1.0/1.0/1.0/5 |
| Quality/freshness        | `data/quality/`                      | Có | baseline + corrupted + repaired |
| Baseline report          | `data/reports/phase1_report.md`      | Có | Khớp metrics/quality/freshness |

### Baseline metrics

| Metric                 |       Giá trị | Diễn giải                             |
| ---------------------- | --------------: | --------------------------------------- |
| `retrieval_hit_rate` |          1.0 | Mọi câu hỏi có `ground_truth_doc_ids` nằm trong top-k retrieval |
| `mean_token_f1`      |          1.0 | Câu trả lời trích xuất từ metadata khớp hoàn toàn ground truth |
| `judge_accuracy`     |          1.0 | LLM judge đánh giá đúng 72/72 |
| `mean_judge_score`   |            5 | Điểm trung bình của judge |
| Ragas, nếu có        |        N/A | Chưa bật; cần `RUN_RAGAS=1` để chạy |

## 8. Data quality và freshness

### Quality checks (baseline)

| Check        | Quality dimension | Ngưỡng/kỳ vọng | Kết quả baseline      | Bằng chứng |
| ------------ | ----------------- | ------------------ | ----------------------- | ------------ |
| row_count | volume | > 0 | PASS (24) | `baseline_quality_report.json` |
| paper_id_null_count | completeness | = 0 | PASS (0) | ditto |
| paper_id_unique | uniqueness | = true | PASS (0 duplicate) | ditto |
| title_null_count | completeness | = 0 | PASS (0) | ditto |
| summary_null_count | completeness | = 0 | PASS (0) | ditto |
| duplicate_row_count | uniqueness | = 0 | PASS (0) | ditto |
| short_nonempty_summary_count | validity | = 0 (summary >= 80 ký tự) | PASS (0) | ditto |
| invalid_age_days_count | validity | = 0 | PASS (0) | ditto |
| stale_row_count | freshness | = 0 (age_days <= 180) | PASS (0) | ditto |

Baseline pass 10/10 checks. Với corrupted dataset: 5/10 (3 summary rỗng, 3 title truncate, 3 noise, 2 duplicate, 3 stale). Repaired: 10/10.

### Freshness

| Thuộc tính               | Giá trị                           |
| -------------------------- | ----------------------------------- |
| Freshness được đo tại | `published` + `age_days` trong clean dataset |
| Timestamp mới nhất       | 2026-08-01 (baseline) |
| Ngưỡng freshness         | 180 ngày |
| Trạng thái baseline      | FRESH (0 stale / 24 rows) |
| Lý do                     | `age_days` 5–175, không có dòng vượt ngưỡng; corrupted có 3 dòng stale (lùi 730 ngày) |

## 9. Corruption scenarios và repair

| Corruption         | Cách tạo | Record bị tác động | Quality signal kỳ vọng | Tác động thực tế | Cách repair   |
| ------------------ | ---------- | ---------------------: | ------------------------ | --------------------- | -------------- |
| Drop latest records | Xóa 3 paper published mới nhất | 3 | Giảm row count; retrieval miss các câu hỏi trỏ tới ID bị xóa | `retrieval_hit_rate` 1.0 → 0.875 | Chạy lại cleaning từ raw snapshot |
| Blank summary | Gán summary = "" | 3 | Summary missing; answer rỗng cho câu summary | `mean_token_f1` 1.0 → 0.7674 | ditto |
| Inject summary noise | Thêm token `CORRUPTED_NOISE` | 3 | Text nhiễu làm retrieval lệch | judge_accuracy 1.0 → 0.7639 | ditto |
| Truncate title | Cắt title còn 18 ký tự | 3 | Exact lookup theo title fail | Góp phần hạ hit rate | ditto |
| Age published date | Lùi published 730 ngày | 3 | Stale row trong freshness | 3 dòng stale (corrupted freshness) | ditto |
| Duplicate rows | Duplicate 2 record | 2 | Duplicate paper_id | duplicate_row_count fail | ditto |

Corruption log:

- Đường dẫn: `data/results/corruption_log.json`
- Trạng thái: Có
- Nhận xét: Log ghi đủ 6 loại corruption, `paper_id` bị tác động, tham số (max_chars, days_added, marker) và baseline/corrupted row count (24 → 23).

Repair không copy/sửa tay dữ liệu: `corruption_flow.py` nạp lại raw snapshot (`load_raw_records`), chạy lại `build_clean_dataframe` để dựng `papers_clean_repaired.*`, sau đó rebuild index và re-evaluate trên cùng test set. Repair phục hồi đủ 24 rows, schema và quality signals trở về baseline.

## 10. So sánh baseline, corrupted và repaired

| Metric/signal            | Baseline | Corrupted | Repaired | Thay đổi do corruption | Mức phục hồi | Nhận xét   |
| ------------------------ | -------: | --------: | -------: | -----------------------: | --------------: | ------------ |
| `retrieval_hit_rate`   |     1.0 |    0.875 |     1.0 |               -0.125 |           0.125 | Drop + truncate title gây miss |
| `mean_token_f1`        |     1.0 |  0.7674 |     1.0 |             -0.2326 |         0.2326 | Blank summary làm answer rỗng |
| `judge_accuracy`       |     1.0 |  0.7639 |     1.0 |             -0.2361 |         0.2361 | Noise/truncate làm judge từ chối |
| `mean_judge_score`     |       5 | 4.0556 |       5 |            -0.9444 |         0.9444 | Tương ứng judge_accuracy |
| Quality checks pass/fail |  10/10 |   5/10 |   10/10 |              -5/10 |          +5/10 | Missing/duplicate/stale fail |
| Freshness status         |  FRESH |   stale |   FRESH |            FRESH→stale |  stale→FRESH | 3 dòng stale do lùi ngày |

Kết luận có quan hệ nhân quả được hỗ trợ bởi artifacts:

1. Drop 3 record mới nhất + truncate title (corruption log) → quality fail (duplicate/missing/stale) và row count giảm → `retrieval_hit_rate` giảm 1.0 → 0.875 → answer cho các câu hỏi trỏ tới ID bị ảnh hưởng dựa vào context thiếu. Bằng chứng: `corruption_log.json`, `corrupted_quality_report.json`, `corrupted_answers.json`.
2. Repair bằng cách chạy lại cleaning từ raw snapshot → quality 10/10, freshness FRESH → `retrieval_hit_rate`, `mean_token_f1`, `judge_accuracy` quay về 1.0. Bằng chứng: `repaired_metrics.json`, `repaired_quality_report.json`, `data/reports/corruption_report.md`.

## 11. Vấn đề tích hợp quan trọng

- **Triệu chứng:** manifest embedding do một máy tạo ghi `persist_path` tuyệt đối (`C:\Users\anh21\...\data\chroma`), khi clone/máy khác gọi `LocalEmbeddingIndex.load()` sẽ trỏ tới đường dẫn không tồn tại.
- **Nguyên nhân:** `build()` ghi `str(persist_path)` tuyệt đối của máy chạy pipeline vào manifest.
- **Cách xử lý:** thêm `_portable_path`/`_resolve_path` trong `src/retrieval/index.py` — manifest lưu path tương đối theo project root, `load()` resolve ngược lại; đồng thời bổ sung run metadata (test_set hash, top_k, LLM provider/model, timestamp, document count) để manifest audit được.
- **Cách xác minh:** rebuild 3 manifest, `test_manifest_paths_are_portable` và `test_build_writes_auditable_run_metadata` pass; `load()` + `search()` + `lookup()` chạy được trên máy khác.

## 12. Giới hạn và hướng cải thiện

| Giới hạn hiện tại | Ảnh hưởng   | Hướng cải thiện có thể kiểm chứng |
| --------------------- | -------------- | ----------------------------------------- |
| Agent demo dùng LLM (`gemini-3.1-flash-lite`) nên kết quả không deterministic giữa các lần chạy | `agent_demo_answers.json` phản ánh output tại thời điểm chạy | Chạy lại `script/run_agent_demo.py` khi cần output mới; retrieval/lookup đã deterministic |
| Ragas chưa bật | Chưa có context_precision/recall, faithfulness, answer_relevancy | Bật `RUN_RAGAS=1` và chạy lại evaluate |
| Crossref không trả `subject` trong snapshot hiện tại | Không có câu hỏi loại categories; ground truth chỉ 3 loại | Dùng query/filter khác hoặc thử lại ở mốc khác để có records có subject |

## 13. Checklist trước khi nộp

- [x] Thông tin nhóm và repository chính xác (4 thành viên).
- [x] Phân công khớp với module, artifact và kết quả thực tế.
- [x] Lệnh tái hiện đã được chạy lại trên phiên bản dùng để nộp.
- [x] Baseline, corrupted và repaired dùng cùng evaluation set (`data/eval/test_set.json`, sha256 ghi trong manifest).
- [x] Bảng metrics khớp với các file trong `data/results/`.
- [x] Quality/freshness conclusions khớp với `data/quality/`.
- [x] Các đường dẫn báo cáo và artifact truy cập được.
- [x] Mỗi thành viên đã hoàn thành báo cáo vai trò riêng (`report/<MSSV>_<HoTen>.md`).
- [x] Không có `.env`, API key, token hoặc secret trong source, report, log hay ảnh.
