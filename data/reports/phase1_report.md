# Báo cáo baseline: chất lượng dữ liệu và RAG

> Báo cáo được sinh từ artifact; N/A nghĩa là chưa có bằng chứng.

## Bằng chứng nguồn dữ liệu

- `source`: Crossref REST API
- `source_mode`: snapshot
- `query`: agentic retrieval augmented generation large language model
- `filter`: from-pub-date:2026-02-07,has-abstract:true
- `raw_api_response`: data/raw/crossref_response.json
- `raw_records`: data/raw/crossref_records.json
- `raw_record_count`: 24
- `clean_record_count`: 24
- `evaluation_sample_count`: 72
- `embedding_model`: sentence-transformers/all-MiniLM-L6-v2
- `collection_name`: papers-baseline
- `run_at_utc`: 2026-08-06T09:31:43.115571+00:00
- `raw_count`: 24
- `clean_count`: 24
- `filtered_missing_required`: 0
- `filtered_invalid_published`: 0
- `duplicates_removed`: 0
- `run_manifest`: data/results/baseline_run_manifest.json
- `test_set_sha256`: 6198fd1bf39c763e7d23237e9c4f9e702d6525026fc359da60f26c3b92bf0bc6

## Kết quả RAG baseline

| Metric | Giá trị |
|---|---:|
| `retrieval_hit_rate` | 1.0000 |
| `mean_token_f1` | 1.0000 |
| `judge_accuracy` | 1.0000 |
| `mean_judge_score` | 5 |

> Chế độ evaluator: `heuristic_fallback`; heuristic fallback: `72/72` mẫu.

## Chất lượng dữ liệu

| Tín hiệu | Chiều chất lượng | Giá trị | Kỳ vọng | Trạng thái |
|---|---|---:|---|---|
| row_count | volume | 24 | > 0 | ĐẠT |
| paper_id_null_count | completeness | 0 | = 0 | ĐẠT |
| paper_id_unique | uniqueness | True | = true | ĐẠT |
| title_null_count | completeness | 0 | = 0 | ĐẠT |
| summary_null_count | completeness | 0 | = 0 | ĐẠT |
| duplicate_paper_id_count | uniqueness | 0 | = 0 | ĐẠT |
| duplicate_row_count | uniqueness | 0 | = 0 | ĐẠT |
| short_nonempty_summary_count | validity | 0 | = 0 (non-empty summary >= 80 chars) | ĐẠT |
| invalid_age_days_count | validity | 0 | = 0 | ĐẠT |
| stale_row_count | freshness | 0 | = 0 (age_days <= 180) | ĐẠT |

## Bằng chứng freshness

- Timestamp nguồn: `published`
- Đầu vào freshness: `['published', 'age_days']`
- Thời điểm tạo báo cáo (UTC): `2026-08-06T09:31:45.670084+00:00`
- Timestamp nguồn mới nhất: `2026-08-01T00:00:00+00:00`
- Timestamp nguồn cũ nhất: `2026-02-12T00:00:00+00:00`
- Ngưỡng: `180` ngày
- Số dòng stale/không hợp lệ/tổng: `0` / `0` / `24`
- Trạng thái: `FRESH`
