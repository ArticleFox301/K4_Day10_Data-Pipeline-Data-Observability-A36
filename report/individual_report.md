# Báo cáo vai trò cá nhân — Day 10: Data Pipeline & Data Observability

## 1. Thông tin cá nhân

| Thông tin | Nội dung |
|---|---|
| Họ và tên | Trần Lương Hoàng Anh |
| MSSV | 2A202601572 |
| Khóa/Lớp | K4 |
| Tên nhóm | A36 |
| Vai trò chính | Thành viên 1 — Data ingestion & cleaning owner |
| Branch | `feature/data-foundation-ingestion-cleaning` |
| Repository | K4_Day10_Data-Pipeline-Data-Observability-A36 |
| Ngày hoàn thành phần việc | 2026-08-06 |

## 2. Vai trò và phạm vi công việc

### Phần việc sở hữu

| Module/deliverable | File/hàm phụ trách | Input | Output bàn giao | Trạng thái |
|---|---|---|---|---|
| Crossref ingestion | `src/ingestion/crossref.py`: `parse_crossref_payload`, `fetch_source_records`, `load_raw_records` | Crossref `/works`, query/filter từ `Settings` | Raw response và 24 `PaperRecord` | Hoàn thành |
| Cleaning và data modeling | `src/ingestion/cleaning.py`: `build_clean_dataframe` | `list[PaperRecord]`, `run_date` | Clean CSV/JSON, helper fields và cleaning stats | Hoàn thành |
| Contract và handoff | `WALKTHROUGH_DATA_FOUNDATION.md` | Schema raw/clean và paths trong `Settings` | Sơ đồ handoff, cleaning rules, validation CP1 | Hoàn thành |

### Việc hỗ trợ ngoài phạm vi chính

| Hoạt động | Thành viên/module được hỗ trợ | Kết quả |
|---|---|---|
| Chuẩn hóa clean contract | Evaluation, retrieval và pipeline owners | Chốt schema đầu vào cho test set/index, stable `paper_id`, `text_for_embedding` và artifact paths |
| Chuẩn bị repair contract | Corruption/integration owner | Repair phải nạp lại raw snapshot và chạy cleaning, không sửa tay corrupted data |

## 3. Kết quả theo vai trò

| Nhiệm vụ | File/hàm/artifact | Kết quả bàn giao | Cách xác minh |
|---|---|---|---|
| Fetch, retry, parse và lưu raw | `src/ingestion/crossref.py`, `data/raw/` | Raw API response 124,548 bytes và 24 records | `python -m pytest tests/test_crossref.py -q` |
| Normalize, validate, dedupe và tạo embedding text | `src/ingestion/cleaning.py`, `data/clean/` | 24 clean records, 24 unique IDs, không có row bị loại | `python -m pytest tests -q` và validation CP1 |
| Mô tả lineage/data contract | `WALKTHROUGH_DATA_FOUNDATION.md` | Mapping Crossref → PaperRecord → clean schema → index metadata | Đối chiếu walkthrough với artifacts |

Output cụ thể gồm:

- `data/raw/crossref_response.json`
- `data/raw/crossref_records.json`
- `data/clean/papers_clean.csv`
- `data/clean/papers_clean.json`
- 6 automated tests cho ingestion và cleaning, tất cả đều pass.

## 4. Giải thích phần kỹ thuật đã thực hiện

### Vấn đề cần giải quyết

Pipeline cần lấy metadata paper từ Crossref theo cách có thể truy vết, chuyển payload không đồng nhất thành schema ổn định và làm sạch dữ liệu trước khi tạo embedding. Nếu DOI, ngày hoặc text không ổn định thì lookup, ground-truth document IDs, freshness và so sánh baseline/corrupted/repaired sẽ không đáng tin cậy.

### Cách triển khai

Crossref client dùng query, filter và `max_results` từ `Settings`. HTTP retry tối đa 4 lần với exponential backoff, tôn trọng `Retry-After` và xử lý `429`, `500`, `502`, `503`, `504`. Raw response được ghi ngay sau khi nhận JSON và trước parse để giữ nguồn gốc khi parse lỗi.

Parser dùng DOI lowercase làm stable `paper_id`, bỏ HTML/JATS khỏi title/abstract, chuẩn hóa whitespace, ghép tên tác giả, loại subject trùng và chuẩn hóa nhiều dạng date-parts/date-time của Crossref. Record thiếu DOI hoặc title bị loại; DOI trùng chỉ giữ một record.

Cleaning chuẩn hóa text/list, yêu cầu `paper_id`, title, summary và published hợp lệ. Date được parse UTC; updated lỗi sẽ fallback published. Duplicate ID ưu tiên summary dài hơn, sau đó updated mới hơn. Dữ liệu được sắp theo published giảm dần và paper ID để kết quả tái lập được. `df.attrs["cleaning_stats"]` lưu raw count, clean count và số row bị filter/dedupe.

### Input, output và contract

| Thành phần | Mô tả |
|---|---|
| Input ingestion | Crossref `/works`; query/filter/rows từ `Settings` |
| Output ingestion | `list[PaperRecord]` và hai JSON trong `data/raw/` |
| Input cleaning | `list[PaperRecord]`, thời điểm chạy UTC |
| Output cleaning | DataFrame và `papers_clean.csv/json` |
| Module phụ thuộc | `core.config.Settings`, `core.utils`, requests, pandas |
| Module sử dụng output | `retrieval.index`, `evaluation.testset`, `pipelines.phase1`, observability |
| Điều kiện lỗi | Network/rate limit, JSON sai shape, raw record thiếu field, date không parse được, missing required text, duplicate DOI |

`text_for_embedding` có dạng ổn định:

```text
Title: {title}
Summary: {summary}
Authors: {authors_joined}
Categories: {categories_joined}
```

`age_days = max(0, run_date_UTC - published_UTC)` theo số ngày lịch.

### Cách xác minh

```powershell
python -m pytest tests -q
python -m compileall -q src
```

- Kết quả mong đợi: parser/loader/cleaner pass; clean IDs unique; required text không rỗng; `age_days >= 0`.
- Kết quả thực tế: `6 passed`; raw 24, clean 24, unique ID 24; missing required 0; invalid date 0; duplicate 0; `age_days` từ 5 đến 175.
- Artifact/log: `data/raw/`, `data/clean/`, `WALKTHROUGH_DATA_FOUNDATION.md`.

## 5. Một quyết định kỹ thuật quan trọng

- **Bối cảnh:** Cần document ID ổn định xuyên suốt raw, clean, index và evaluation.
- **Các phương án đã cân nhắc:** dùng số thứ tự dòng; hash title; dùng URL; dùng DOI chuẩn hóa.
- **Phương án đã chọn:** DOI sau khi trim và chuyển lowercase.
- **Lý do:** DOI là định danh do nguồn cung cấp, không phụ thuộc thứ tự fetch và ít thay đổi hơn title/URL. Lowercase tránh duplicate chỉ khác cách viết hoa.
- **Bằng chứng:** 24 raw records tạo 24 clean IDs unique; sample ID có thể truy ngược từ clean về raw.

## 6. Một lỗi hoặc blocker đã xử lý

- **Triệu chứng:** phiên bản ingestion ban đầu parse payload trước rồi mới lưu raw response, trái contract “lưu raw trước parse”.
- **Nguyên nhân gốc:** thứ tự gọi `parse_crossref_payload` và `write_json` chưa đúng lineage requirement.
- **Cách xử lý:** chuyển thao tác ghi `crossref_response.json` lên ngay sau khi nhận JSON và trước parser.
- **Cách xác minh:** fetch tạo đủ raw response/raw records; 3 ingestion tests pass và toàn bộ ingestion/cleaning có 6 tests pass.
- **Điều học được:** raw artifact phải tồn tại độc lập với thành công của bước transform để có thể audit và replay.

Ngoài ra, sandbox ban đầu chặn kết nối Crossref; sau khi được cấp quyền network, fetch thành công 24 records. `.venv` hiện chưa cài dependencies; việc kiểm thử dùng Python 3.12 hệ thống có đủ package.

## 7. Hiểu biết về luồng end-to-end

1. Crossref trả payload, pipeline lưu raw response, parse thành `PaperRecord`, cleaning thành clean dataframe, sau đó `LocalEmbeddingIndex` dùng `text_for_embedding` để tạo MiniLM embeddings và Chroma collection.
2. Evaluation set lấy câu hỏi và ground truth từ cleaned data; `ground_truth_doc_ids` chính là stable `paper_id`. Retrieval hit khi kết quả chứa ID đúng, còn answer metrics so câu trả lời với ground truth.
3. Quality checks đo completeness, validity và uniqueness của dataset; freshness tập trung vào published/`age_days` và mức độ mới so với threshold.
4. Phải giữ cùng test set cho ba trạng thái để metric thay đổi phản ánh corruption/repair, không phải do câu hỏi thay đổi.
5. Repair thành công khi dữ liệu được tái tạo từ raw/source đáng tin, quality/freshness phục hồi và metrics repaired tiến gần hoặc trở lại baseline trên cùng test set.

## 8. Phân tích kết quả hiện có

| Metric/signal | Kết quả hiện tại | Nhận xét |
|---|---:|---|
| Raw records | 24 | Đã lưu response và parsed records |
| Clean records | 24 | Không mất record ở snapshot hiện tại |
| Unique paper IDs | 24/24 | Pass uniqueness CP1 |
| Missing required | 0 | Pass completeness ở clean input |
| Invalid published | 0 | Pass date validity |
| Duplicates removed | 0 | Snapshot hiện tại không có DOI trùng |
| `age_days` | 5–175 | Đã tính từ published và run date UTC |

Các metrics retrieval/answer, quality report, freshness report, corrupted và repaired chưa được tạo vì thuộc phần tích hợp/evaluation/observability và Phase 2. Tôi không kết luận tác động corruption khi chưa có artifact đo lường.

## 9. Điều học được và hướng cải thiện

1. Lưu raw trước transform giúp pipeline có lineage và có thể replay khi parser thay đổi hoặc lỗi.
2. Stable ID, deterministic dedupe và cleaning counts là data contract cần thiết cho observability.
3. Chất lượng `text_for_embedding` và tính ổn định của `paper_id` ảnh hưởng trực tiếp đến retrieval và độ hợp lệ của evaluation.

Nếu có thêm thời gian, tôi sẽ thêm một cleaning audit artifact riêng cho từng record bị loại/dedupe, kèm reason code, rồi kiểm tra tự động rằng document count trong Chroma khớp clean count.

## 10. Cam kết của thành viên

- [x] Nội dung báo cáo phản ánh đúng phần việc và mức hiểu của tôi.
- [x] Tôi có thể giải thích luồng end-to-end, không chỉ module mình phụ trách.
- [x] Mọi kết luận về kết quả đều có artifact hoặc metric để đối chiếu.
- [x] Tôi không ghi “đã chạy thành công” cho phần chưa được kiểm chứng.
- [x] Báo cáo không chứa `.env`, API key, token hoặc secret.
- [x] Báo cáo này không phải bản sao nguyên văn của báo cáo nhóm hoặc báo cáo thành viên khác.

**Họ và tên:** Trần Lương Hoàng Anh
**Ngày xác nhận:** 2026-08-06
