# Baseline data quality and RAG report

> This report is generated from pipeline artifacts; N/A means evidence was not provided.

## Source evidence

- `source`: Crossref REST API
- `source_mode`: snapshot
- `query`: agentic retrieval augmented generation large language model
- `filter`: from-pub-date:2026-02-07,has-abstract:true
- `raw_api_response`: C:\Users\anh21\Downloads\K4_Day10_Data-Pipeline-Data-Observability-A36\data\raw\crossref_response.json
- `raw_records`: C:\Users\anh21\Downloads\K4_Day10_Data-Pipeline-Data-Observability-A36\data\raw\crossref_records.json
- `raw_record_count`: 24
- `clean_record_count`: 24
- `evaluation_sample_count`: 72
- `embedding_model`: sentence-transformers/all-MiniLM-L6-v2
- `collection_name`: papers-baseline
- `run_at_utc`: 2026-08-06T09:08:13.810540+00:00
- `raw_count`: 24
- `clean_count`: 24
- `filtered_missing_required`: 0
- `filtered_invalid_published`: 0
- `duplicates_removed`: 0

## RAG baseline

| Metric | Value |
|---|---:|
| `retrieval_hit_rate` | 1.0000 |
| `mean_token_f1` | 1.0000 |
| `judge_accuracy` | 1.0000 |
| `mean_judge_score` | 5 |

## Data quality

| Signal | Dimension | Value | Expectation | Status |
|---|---|---:|---|---|
| row_count | volume | 24 | > 0 | PASS |
| paper_id_null_count | completeness | 0 | = 0 | PASS |
| paper_id_unique | uniqueness | True | = true | PASS |
| title_null_count | completeness | 0 | = 0 | PASS |
| summary_null_count | completeness | 0 | = 0 | PASS |
| duplicate_paper_id_count | uniqueness | 0 | = 0 | PASS |
| duplicate_row_count | uniqueness | 0 | = 0 | PASS |
| short_nonempty_summary_count | validity | 0 | = 0 (non-empty summary >= 80 chars) | PASS |
| invalid_age_days_count | validity | 0 | = 0 | PASS |
| stale_row_count | freshness | 0 | = 0 (age_days <= 180) | PASS |

## Freshness evidence

- Source timestamp: `published`
- Generated at (UTC): `2026-08-06T09:08:17.389297+00:00`
- Latest source timestamp: `2026-08-01T00:00:00+00:00`
- Oldest source timestamp: `2026-02-12T00:00:00+00:00`
- Threshold: `180` days
- Stale/invalid/total rows: `0` / `0` / `24`
- Status: `FRESH`
