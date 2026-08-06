# Báo cáo vai trò cá nhân — Day 10: Data Pipeline & Data Observability

## 1. Thông tin cá nhân

| Thông tin | Nội dung |
|---|---|
| Họ và tên | Trần Lương Hoàng Anh |
| MSSV | 2A202601572 |
| Khóa/Lớp | K4 |
| Tên nhóm | A36 |
| Vai trò chính | Source owner (Crossref ingestion, raw lineage); hỗ trợ cleaning và repair |
| Branch | `feature/data-foundation-ingestion-cleaning`, `role-1`, `role-1-phase2` |
| Repository | K4_Day10_Data-Pipeline-Data-Observability-A36 |
| Ngày hoàn thành phần việc | 2026-08-06 |

## 2. Vai trò và phạm vi công việc

### Phần việc sở hữu

| Module/deliverable | File/hàm phụ trách | Input | Output bàn giao | Trạng thái |
|---|---|---|---|---|
| Crossref ingestion | `src/ingestion/crossref.py`: `parse_crossref_payload`, `fetch_source_records`, `load_raw_records` | Crossref `/works`, query/filter từ `Settings` | `data/raw/crossref_response.json`, `data/raw/crossref_records.json` (24 records) | Hoàn thành |
| Hỗ trợ cleaning và data contract | `src/ingestion/cleaning.py`: `build_clean_dataframe` | `list[PaperRecord]`, `run_date` | Clean schema, cleaning stats và raw-to-clean lineage | Hoàn thành |
| Hỗ trợ corruption có chủ đích | `src/ingestion/corruption.py`: `corrupt_clean_dataframe` | Cleaned dataframe | Corruption scenarios và log có thể truy ngược về raw | Hoàn thành |
| Xác minh repair contract | `src/pipelines/corruption_flow.py` (phần nạp raw + chạy lại cleaning) | Raw snapshot | Xác minh `papers_clean_repaired.{csv,json}` được dựng lại từ raw | Hoàn thành |
| Tests ingestion/cleaning | `tests/test_crossref.py`, `tests/test_cleaning.py`, `tests/test_corruption.py` | — | 8 tests trực tiếp phụ trách pass | Hoàn thành |

### Việc hỗ trợ ngoài phạm vi chính

| Hoạt động | Thành viên/module được hỗ trợ | Kết quả |
|---|---|---|
| Chuẩn hóa clean contract | Evaluation, retrieval và pipeline owners | Chốt `paper_id`, `text_for_embedding`, `age_days` và artifact paths để test set/index dùng chung |
| Chuẩn bị repair contract | Corruption/integration owner | Repair phải nạp lại raw snapshot và chạy cleaning, không sửa tay corrupted data |

## 3. Kết quả theo vai trò

| Nhiệm vụ | File/hàm/artifact | Kết quả bàn giao | Cách xác minh |
|---|---|---|---|
| Fetch, retry, parse và lưu raw | `crossref.py`, `data/raw/` | Raw API response và 24 `PaperRecord`; lưu raw trước parse | `python -m pytest tests/test_crossref.py -q` |
| Normalize, validate, dedupe và tạo embedding text | `cleaning.py`, `data/clean/` | 24 clean records, 24 unique IDs, không row bị loại; `age_days` 5–175 | `python -m pytest tests/test_cleaning.py -q`, cleaning stats |
| Corruption và repair | `corruption.py`, `corruption_flow.py` | 6 loại lỗi có log (24 → 23 rows); repaired 24 rows từ raw snapshot | `python -m pytest tests/test_corruption.py -q`, `corruption_log.json` |

## 4. Giải thích phần kỹ thuật đã thực hiện

### Vấn đề cần giải quyết

Pipeline cần lấy metadata paper từ Crossref theo cách truy vết, chuyển payload không đồng nhất thành schema ổn định, và tạo dữ liệu lỗi có chủ đích để chứng minh quality/retrieval thay đổi. Nếu DOI, ngày hoặc text không ổn định thì lookup, ground-truth ID, freshness và so sánh ba trạng thái sẽ không đáng tin.

### Cách triển khai

Crossref client dùng query, filter và `max_results` từ `Settings`; HTTP retry tối đa 4 lần, exponential backoff, tôn trọng `Retry-After`, xử lý 429/500/502/503/504. Raw response được ghi ngay sau khi nhận JSON và trước parse để giữ lineage khi parse lỗi. Parser dùng DOI lowercase làm `paper_id`, bỏ HTML/JATS, chuẩn hóa whitespace, ghép tên tác giả, loại subject trùng, chuẩn hóa date-parts/date-time.

Cleaning yêu cầu `paper_id`, title, summary, published hợp lệ; date parse UTC; updated lỗi fallback published; dedupe DOI ưu tiên summary dài/updated mới; sắp xếp deterministic; `df.attrs["cleaning_stats"]` lưu raw/clean count và số row bị filter/dedupe.

Corruption tạo 6 loại lỗi deterministic: drop 3 record published mới nhất, blank summary 3, inject `CORRUPTED_NOISE` 3, truncate title 3 (18 ký tự), lùi published 730 ngày 3, duplicate 2. Mỗi sự kiện ghi `paper_id`, tham số và count vào `corruption_log.json`; input baseline không bị mutate.

### Input, output và contract

| Thành phần | Mô tả |
|---|---|
| Input ingestion | Crossref `/works`; query/filter/rows từ `Settings` |
| Output ingestion | `list[PaperRecord]` và hai JSON trong `data/raw/` |
| Input cleaning | `list[PaperRecord]`, run date UTC |
| Output cleaning | DataFrame và `papers_clean.{csv,json}` |
| Input corruption | Cleaned dataframe (>= 8 records) |
| Output corruption | `papers_clean_corrupted.*`, `corruption_log.json` |
| Repair | Nạp lại `data/raw/crossref_records.json` + chạy lại `build_clean_dataframe` |
| Điều kiện lỗi | Network/rate limit, JSON sai shape, raw record thiếu field, date không parse được, missing required text, duplicate DOI, dataframe quá nhỏ |

`text_for_embedding` có dạng ổn định `Title: … / Summary: … / Authors: … / Categories: …`; `age_days = max(0, run_date_UTC - published_UTC)`.

### Cách xác minh

```powershell
python -m pytest tests -q
```

- Kết quả thực tế: raw 24, clean 24, unique ID 24, missing required 0, invalid date 0, duplicate 0; corruption 24 → 23 rows; repaired 24 rows; toàn bộ 31 tests của repo pass.

## 5. Một quyết định kỹ thuật quan trọng

- **Bối cảnh:** cần document ID ổn định xuyên suốt raw, clean, index và evaluation.
- **Các phương án đã cân nhắc:** số thứ tự dòng; hash title; URL; DOI chuẩn hóa.
- **Phương án đã chọn:** DOI sau khi trim/lowercase.
- **Lý do:** DOI do nguồn cung cấp, không phụ thuộc thứ tự fetch, ít thay đổi hơn title/URL; lowercase tránh duplicate chỉ khác hoa thường.
- **Bằng chứng:** 24 raw → 24 clean IDs unique; ID truy ngược được từ clean về raw.

## 6. Một lỗi hoặc blocker đã xử lý

- **Triệu chứng:** phiên bản ingestion ban đầu parse payload trước rồi mới lưu raw response, trái contract "lưu raw trước parse".
- **Nguyên nhân gốc:** thứ tự gọi `parse_crossref_payload` và `write_json` chưa đúng lineage requirement.
- **Cách xử lý:** chuyển `write_json(crossref_response.json)` lên ngay sau khi nhận JSON và trước parser.
- **Cách xác minh:** fetch tạo đủ raw response/raw records; 3 ingestion tests pass.
- **Điều học được:** raw artifact phải tồn tại độc lập với thành công của bước transform để audit và replay.

## 7. Hiểu biết về luồng end-to-end

1. Crossref trả payload → raw response/records → cleaning → `text_for_embedding` cho index.
2. Index metadata giữ nguyên `paper_id`; test set trỏ `ground_truth_doc_ids` vào `paper_id`.
3. Quality checks đo completeness/validity/uniqueness; freshness dựa trên `published`/`age_days`.
4. Corruption làm hỏng dữ liệu; cùng test set đo baseline/corrupted/repaired.
5. Repair = chạy lại cleaning từ raw snapshot, không sửa tay answers/metrics.

## 8. Phân tích kết quả hiện có

| Metric/signal | Kết quả hiện tại | Nhận xét |
|---|---:|---|
| Raw records | 24 | Response + parsed records đã lưu |
| Clean records | 24 | Không mất record ở snapshot hiện tại |
| Unique paper IDs | 24/24 | Pass uniqueness |
| Missing required | 0 | Pass completeness |
| Invalid published | 0 | Pass date validity |
| Duplicates removed | 0 | Snapshot không có DOI trùng |
| `age_days` | 5–175 | Đã tính từ published và run date UTC |
| Corrupted rows | 23 | 6 loại corruption có log |

Để đo tác động của phần corruption/repair, nhóm giữ nguyên một test set 24 câu (8 summary, 8 authors, 8 date), cùng top-k=4 và dùng `gemini-3.5-flash-lite` làm LLM judge. Cả 72 lượt chấm của ba trạng thái đều gọi Gemini thành công, không dùng heuristic fallback.

| Evaluation metric | Baseline | Corrupted | Repaired |
|---|---:|---:|---:|
| `retrieval_hit_rate` | 1.0000 | 0.6250 | 1.0000 |
| `mean_token_f1` | 1.0000 | 0.5104 | 1.0000 |
| `judge_accuracy` | 1.0000 | 0.5000 | 1.0000 |
| `mean_judge_score` | 5.0000 | 3.0833 | 5.0000 |

Corruption khiến 9/24 câu không còn lấy đúng document trong top-k và chỉ 12/24 câu được judge xác nhận đúng. Repair dựng lại clean data từ raw snapshot nên phục hồi đủ document, nội dung và toàn bộ metric về baseline. Ragas được bỏ qua có chủ đích vì đây là lượt chạy nhanh/tiết kiệm; các metric bắt buộc và LLM judge vẫn được thực thi đầy đủ.

## 9. Điều học được và hướng cải thiện

1. Lưu raw trước transform giúp pipeline có lineage và replay được.
2. Stable ID, deterministic dedupe và cleaning counts là data contract cho observability.
3. `text_for_embedding` và tính ổn định của `paper_id` ảnh hưởng trực tiếp đến retrieval và evaluation.

Nếu có thêm thời gian, tôi sẽ thêm audit artifact riêng cho từng record bị loại/dedupe kèm reason code, và kiểm tra tự động document count trong Chroma khớp clean count.

## 10. Cam kết của thành viên

- [x] Nội dung báo cáo phản ánh đúng phần việc và mức hiểu của tôi.
- [x] Tôi có thể giải thích luồng end-to-end, không chỉ module mình phụ trách.
- [x] Mọi kết luận về kết quả đều có artifact hoặc metric để đối chiếu.
- [x] Tôi không ghi "đã chạy thành công" cho phần chưa được kiểm chứng.
- [x] Báo cáo không chứa `.env`, API key, token hoặc secret.
- [x] Báo cáo này không phải bản sao nguyên văn của báo cáo nhóm hoặc báo cáo thành viên khác.

**Họ và tên:** Trần Lương Hoàng Anh
**Ngày xác nhận:** 2026-08-06
