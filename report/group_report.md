# Group Report — Day 10: Data Pipeline & Data Observability

> Dùng mẫu này cho báo cáo chung của nhóm 3–5 thành viên. Thay toàn bộ nội dung trong dấu `[ ]` bằng thông tin và kết quả thực tế. Xóa các dòng hướng dẫn không còn cần thiết trước khi nộp.

## 1. Thông tin bài nộp

| Thông tin         | Nội dung                  |
| ------------------ | -------------------------- |
| Khóa/Lớp         | K4              |
| Tên nhóm         | A36     |
| Repository         | K4_Day10_Data-Pipeline-Data-Observability-A36 |
| Ngày cập nhật | 2026-08-06               |

### Thành viên và phân công

| STT | Họ và tên | MSSV | Vai trò chính | Module/deliverable sở hữu |
| --: | --- | --- | --- | --- |
| 1 | Trần Lương Hoàng Anh | 2A202601572 | Data ingestion & cleaning owner | `crossref.py`, `cleaning.py`, raw/clean artifacts và data contract |
| 2 | [Họ tên] | [MSSV] | [Vai trò] | [File, hàm hoặc artifact] |
| 3 | [Họ tên] | [MSSV] | [Vai trò] | [File, hàm hoặc artifact] |

## 2. Tóm tắt kết quả

Viết từ 150–250 từ, trả lời ngắn gọn:

- Nhóm đã hoàn thành những phần nào?
- Baseline pipeline đã tạo ra các artifact nào?
- Corruption nào ảnh hưởng rõ nhất đến data quality hoặc agent?
- Repair đã phục hồi được chỉ số nào?
- Blocker hoặc giới hạn quan trọng nhất còn lại là gì?

**Tóm tắt của nhóm:**

Tại mốc hiện tại, thành viên 1 đã hoàn thành khối ingestion và cleaning của baseline. Pipeline lấy 24 paper từ Crossref REST API, lưu nguyên raw response trước khi parse và lưu 24 records theo schema `PaperRecord`. DOI được chuẩn hóa lowercase để làm stable `paper_id`. Bước cleaning chuẩn hóa title, summary, authors, categories và timestamp; kiểm tra field bắt buộc; dedupe theo DOI; tính `age_days`; đồng thời tạo `text_for_embedding` cho vector index. Snapshot hiện tại tạo 24 clean records với 24 ID unique, không có record thiếu field bắt buộc, ngày không hợp lệ hoặc duplicate. Sáu automated tests của ingestion/cleaning đều pass. Raw và clean artifacts đã sẵn sàng để bàn giao cho thành viên phụ trách evaluation/observability và integration. Baseline end-to-end, embedding index, evaluation metrics, quality/freshness report và Phase 2 chưa được chạy nên báo cáo chưa đưa ra kết luận về tác động corruption hoặc mức phục hồi. Blocker hiện tại là các module còn lại vẫn cần được hoàn thiện và provider credential chưa được cấu hình để chạy phần LLM.

## 3. Kiến trúc và luồng dữ liệu

### Luồng end-to-end

Điều chỉnh sơ đồ dưới đây nếu cách triển khai thực tế của nhóm khác starter:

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
| Cleaning          | `list[PaperRecord]` | Normalize text/list/date, validate required fields, dedupe DOI, tạo helper fields | `data/clean/papers_clean.csv`, `data/clean/papers_clean.json` | Trần Lương Hoàng Anh |
| Embedding/index   | [Input]        | [Model/index config]       | [Đường dẫn artifact] | [Thành viên] |
| Evaluation        | [Input]        | [Test set và metrics]     | [Đường dẫn artifact] | [Thành viên] |
| Observability     | [Input]        | [Quality/freshness checks] | [Đường dẫn artifact] | [Thành viên] |
| Corruption/repair | [Input]        | [Corruption và repair]    | [Đường dẫn artifact] | [Thành viên] |
| Orchestration     | [Input]        | [Thứ tự chạy]           | [Reports/metrics]        | [Thành viên] |

## 4. Cách tái hiện kết quả

### Cấu hình không chứa secret

| Biến/cấu hình             | Giá trị sử dụng |
| ---------------------------- | ------------------- |
| `LLM_PROVIDER`             | `gemini` (credential chưa cấu hình) |
| `LLM_MODEL`                | `gemini-2.5-flash` |
| Embedding model              | `sentence-transformers/all-MiniLM-L6-v2` |
| Số lượng Crossref records | 24 |
| Retrieval `top_k`           | 4 |
| Freshness threshold          | 180 ngày |
| Random seed, nếu có        | Không áp dụng cho ingestion/cleaning |

Không dán nội dung API key hoặc file `.env` vào báo cáo.

### Lệnh cài đặt

Chỉ giữ lại cách nhóm đã dùng.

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

Hoặc với môi trường `pip` đã kích hoạt:

```bash
python script/run_phase1.py
```

Corruption flow:

```bash
uv run python script/run_corruption_flow.py
```

Hoặc với môi trường `pip` đã kích hoạt:

```bash
python script/run_corruption_flow.py
```

### Kết quả tái hiện

| Lệnh             | Trạng thái                                    | Thời điểm chạy gần nhất | Bằng chứng                         |
| ----------------- | ----------------------------------------------- | ----------------------------- | ------------------------------------ |
| Baseline pipeline | Hoàn thành một phần: ingestion + cleaning | 2026-08-06 | `data/raw/`, `data/clean/`, 6 tests pass |
| Corruption flow   | Chưa chạy | Chưa áp dụng | Phase 2 chỉ chạy sau khi baseline hoàn chỉnh |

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

Giải thích cách nhóm tạo `text_for_embedding`, document ID và `age_days`:

Document ID là DOI sau khi trim/lowercase và được giữ nguyên từ raw qua clean/index metadata. `text_for_embedding` ghép các section `Title`, `Summary`, `Authors`, `Categories`, không thêm URL hoặc `age_days` để tránh noise. `age_days` là số ngày giữa run date UTC và published UTC, clamp tối thiểu bằng 0.

## 6. Evaluation setup

| Thành phần                             | Cấu hình thực tế          |
| ---------------------------------------- | ----------------------------- |
| Số câu hỏi                            | Chưa tạo                 |
| Các `question_type`                    | Dự kiến: summary, authors, date, categories |
| Ground-truth document ID                 | DOI lowercase từ clean `paper_id`; phải tồn tại trong index |
| Embedding model                          | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector store/collection                  | ChromaDB, `papers-baseline` |
| Retrieval `top_k`                       | 4 |
| LLM provider/model                       | Gemini / `gemini-2.5-flash`; credential chưa cấu hình |
| Test set dùng chung cho ba trạng thái | `data/eval/test_set.json`; chưa tạo |

Giải thích vì sao test set được giữ nguyên khi đánh giá baseline, corrupted và repaired:

Test set phải được giữ nguyên để mọi thay đổi metric giữa baseline, corrupted và repaired phản ánh thay đổi dữ liệu/index thay vì thay đổi độ khó hoặc ground truth của câu hỏi.

## 7. Kết quả baseline

### Artifact checklist

| Artifact                 | Đường dẫn thực tế                | Trạng thái | Ghi chú   |
| ------------------------ | -------------------------------------- | ------------ | ---------- |
| Raw response/records     | `data/raw/`                          | Có | Response và 24 parsed records |
| Cleaned dataset          | `data/clean/`                        | Có | CSV/JSON, 24 records và 24 unique IDs |
| Embedding manifest/index | `data/embeddings/`                   | Thiếu | Chờ integration owner build index |
| Evaluation set           | `data/eval/`                         | Thiếu | Chờ evaluation owner |
| Baseline metrics         | `data/results/baseline_metrics.json` | Thiếu | Chưa chạy baseline end-to-end |
| Quality/freshness        | `data/quality/`                      | Thiếu | Chờ observability owner |
| Baseline report          | `data/reports/phase1_report.md`      | Thiếu | Chỉ tạo sau khi metrics/quality có thật |

### Baseline metrics

| Metric                 |       Giá trị | Diễn giải                             |
| ---------------------- | --------------: | --------------------------------------- |
| `retrieval_hit_rate` |     [Giá trị] | [Ý nghĩa trong kết quả của nhóm]  |
| `mean_token_f1`      |     [Giá trị] | [Diễn giải]                           |
| `judge_accuracy`     |     [Giá trị] | [Diễn giải]                           |
| `mean_judge_score`   |     [Giá trị] | [Diễn giải]                           |
| Ragas, nếu có        | [Giá trị/N/A] | [Diễn giải hoặc lý do không chạy] |

## 8. Data quality và freshness

### Quality checks

| Check        | Quality dimension | Ngưỡng/kỳ vọng | Kết quả baseline      | Bằng chứng |
| ------------ | ----------------- | ------------------ | ----------------------- | ------------ |
| [Tên check] | [Dimension]       | [Ngưỡng]         | [Pass/Fail + giá trị] | [Artifact]   |
| [Tên check] | [Dimension]       | [Ngưỡng]         | [Pass/Fail + giá trị] | [Artifact]   |

### Freshness

| Thuộc tính               | Giá trị                           |
| -------------------------- | ----------------------------------- |
| Freshness được đo tại | [Dataset/index/artifact]            |
| Timestamp mới nhất       | [Giá trị]                         |
| Ngưỡng freshness         | [Giá trị]                         |
| Trạng thái baseline      | [Fresh/Stale/Unknown]               |
| Lý do                     | [Giải thích dựa trên số liệu] |

## 9. Corruption scenarios và repair

| Corruption         | Cách tạo | Record bị tác động | Quality signal kỳ vọng | Tác động thực tế | Cách repair   |
| ------------------ | ---------- | ---------------------: | ------------------------ | --------------------- | -------------- |
| [Loại corruption] | [Mô tả]  |          [Số lượng] | [Kỳ vọng]              | [Artifact/metric]     | [Cách repair] |
| [Loại corruption] | [Mô tả]  |          [Số lượng] | [Kỳ vọng]              | [Artifact/metric]     | [Cách repair] |

Corruption log:

- Đường dẫn: `data/results/corruption_log.json`
- Trạng thái: [Có/Thiếu]
- Nhận xét: [Log có đủ loại corruption, record bị tác động và tham số hay không?]

Giải thích cách repair đảm bảo dữ liệu được phục hồi từ nguồn đáng tin cậy thay vì chỉ che kết quả lỗi:

[Giải thích tại đây.]

## 10. So sánh baseline, corrupted và repaired

| Metric/signal            | Baseline | Corrupted | Repaired | Thay đổi do corruption | Mức phục hồi | Nhận xét   |
| ------------------------ | -------: | --------: | -------: | -----------------------: | --------------: | ------------ |
| `retrieval_hit_rate`   |      [ ] |       [ ] |      [ ] |                      [ ] |             [ ] | [Nhận xét] |
| `mean_token_f1`        |      [ ] |       [ ] |      [ ] |                      [ ] |             [ ] | [Nhận xét] |
| `judge_accuracy`       |      [ ] |       [ ] |      [ ] |                      [ ] |             [ ] | [Nhận xét] |
| `mean_judge_score`     |      [ ] |       [ ] |      [ ] |                      [ ] |             [ ] | [Nhận xét] |
| Quality checks pass/fail |      [ ] |       [ ] |      [ ] |                      [ ] |             [ ] | [Nhận xét] |
| Freshness status         |      [ ] |       [ ] |      [ ] |                      [ ] |             [ ] | [Nhận xét] |

Nêu ít nhất hai kết luận có quan hệ nhân quả được hỗ trợ bởi artifacts:

1. [Corruption/data change] → [quality/freshness signal] → [retrieval/answer metric].
2. [Repair action] → [quality/freshness recovery] → [agent metric recovery hoặc lý do chưa recovery].

Không kết luận corruption “có tác động” nếu số liệu không cho thấy thay đổi. Nếu kết quả khác kỳ vọng, mô tả giả thuyết và cách nhóm đã kiểm tra.

## 11. Vấn đề tích hợp quan trọng

Mô tả một vấn đề phát sinh khi ghép các module trong pipeline và cách nhóm xử lý:

- **Triệu chứng:** raw response ban đầu chỉ được ghi sau khi parser chạy thành công, không đúng yêu cầu lineage.
- **Nguyên nhân:** thứ tự transform và persist trong `fetch_source_records` chưa theo raw-first contract.
- **Cách xử lý:** ghi `crossref_response.json` ngay sau khi nhận JSON, rồi mới parse và ghi `crossref_records.json`.
- **Cách xác minh:** fetch tạo đủ hai raw artifacts; `python -m pytest tests -q` trả về `6 passed`.

## 12. Giới hạn và hướng cải thiện

| Giới hạn hiện tại | Ảnh hưởng   | Hướng cải thiện có thể kiểm chứng |
| --------------------- | -------------- | ----------------------------------------- |
| Baseline mới hoàn thành ingestion/cleaning | Chưa có retrieval/answer metrics hoặc report | Hoàn thiện test set, quality/reporting và `phase1.py`, sau đó chạy entrypoint end-to-end |
| `.venv` chưa có dependencies và LLM credential đang trống | Chưa tái hiện được pipeline LLM trong virtual environment chuẩn | Chạy `uv sync --extra dev` và cấu hình credential cục bộ, không commit `.env` |

## 13. Checklist trước khi nộp

- [ ] Thông tin nhóm và repository chính xác.
- [ ] Phân công khớp với module, artifact và kết quả thực tế.
- [ ] Lệnh tái hiện đã được chạy lại trên phiên bản dùng để nộp.
- [ ] Baseline, corrupted và repaired dùng cùng evaluation set.
- [ ] Bảng metrics khớp với các file trong `data/results/`.
- [ ] Quality/freshness conclusions khớp với `data/quality/`.
- [ ] Các đường dẫn báo cáo và artifact truy cập được.
- [ ] Mỗi thành viên đã hoàn thành báo cáo vai trò riêng.
- [ ] Không có `.env`, API key, token hoặc secret trong source, report, log hay ảnh.
