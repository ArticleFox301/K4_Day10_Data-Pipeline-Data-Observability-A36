# Báo cáo bằng chứng: tác động của dữ liệu lỗi lên RAG

> Ba trạng thái phải dùng cùng test set, top-k, embedding model và cấu hình LLM.

## Định danh thử nghiệm

- Test-set SHA-256: `6198fd1bf39c763e7d23237e9c4f9e702d6525026fc359da60f26c3b92bf0bc6`
- Retrieval top-k: `4`
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- LLM: `gemini/gemini-3.5-flash`

## So sánh RAG metrics

| Metric | Baseline | Corrupted | Repaired | Delta corruption | Mức phục hồi |
|---|---:|---:|---:|---:|---:|
| `retrieval_hit_rate` | 1.0000 | 0.8750 | 1.0000 | -0.1250 | 0.1250 |
| `mean_token_f1` | 1.0000 | 0.7674 | 1.0000 | -0.2326 | 0.2326 |
| `judge_accuracy` | 1.0000 | 0.7639 | 1.0000 | -0.2361 | 0.2361 |
| `mean_judge_score` | 5 | 4.0556 | 5 | -0.9444 | 0.9444 |

### Trạng thái evaluator

- Baseline: Chế độ evaluator: `heuristic_fallback`; heuristic fallback: `72/72` mẫu.
- Corrupted: Chế độ evaluator: `heuristic_fallback`; heuristic fallback: `72/72` mẫu.
- Repaired: Chế độ evaluator: `heuristic_fallback`; heuristic fallback: `72/72` mẫu.

## Tín hiệu dữ liệu quan sát được

| Trạng thái | Số dòng | Quality checks | Dòng stale | Timestamp lỗi | Fresh? |
|---|---:|---:|---:|---:|---|
| Corrupted | 23 | 5/10 | 3 | 0 | không |
| Repaired | 24 | 10/10 | 0 | 0 | có |

## Bằng chứng theo từng câu hỏi

| Câu hỏi | Document kỳ vọng | Corruption | Hit B/C/R | Token F1 B/C/R |
|---|---|---|---|---|
| `10.2118/234689-pa::summary` | `10.2118/234689-pa` | drop_latest_records | 1/0/1 | 1.000/0.140/1.000 |
| `10.2118/234689-pa::authors` | `10.2118/234689-pa` | drop_latest_records | 1/0/1 | 1.000/0.000/1.000 |
| `10.2118/234689-pa::date` | `10.2118/234689-pa` | drop_latest_records | 1/0/1 | 1.000/0.000/1.000 |
| `10.1007/s10278-026-02086-9::summary` | `10.1007/s10278-026-02086-9` | drop_latest_records | 1/0/1 | 1.000/0.000/1.000 |
| `10.1007/s10278-026-02086-9::authors` | `10.1007/s10278-026-02086-9` | drop_latest_records | 1/0/1 | 1.000/0.000/1.000 |
| `10.1007/s10278-026-02086-9::date` | `10.1007/s10278-026-02086-9` | drop_latest_records | 1/0/1 | 1.000/0.000/1.000 |
| `10.21203/rs.3.rs-10178277/v1::summary` | `10.21203/rs.3.rs-10178277/v1` | drop_latest_records | 1/0/1 | 1.000/0.111/1.000 |
| `10.21203/rs.3.rs-10178277/v1::authors` | `10.21203/rs.3.rs-10178277/v1` | drop_latest_records | 1/0/1 | 1.000/0.000/1.000 |
| `10.21203/rs.3.rs-10178277/v1::date` | `10.21203/rs.3.rs-10178277/v1` | drop_latest_records | 1/0/1 | 1.000/0.000/1.000 |
| `10.2196/preprints.106157::summary` | `10.2196/preprints.106157` | blank_summary | 1/1/1 | 1.000/0.000/1.000 |
| `10.2196/preprints.106157::authors` | `10.2196/preprints.106157` | blank_summary | 1/1/1 | 1.000/1.000/1.000 |
| `10.2196/preprints.106157::date` | `10.2196/preprints.106157` | blank_summary | 1/1/1 | 1.000/1.000/1.000 |
| `10.3390/buildings16132637::summary` | `10.3390/buildings16132637` | blank_summary | 1/1/1 | 1.000/0.000/1.000 |
| `10.3390/buildings16132637::authors` | `10.3390/buildings16132637` | blank_summary | 1/1/1 | 1.000/1.000/1.000 |
| `10.3390/buildings16132637::date` | `10.3390/buildings16132637` | blank_summary | 1/1/1 | 1.000/1.000/1.000 |
| `10.21079/11681/50309::summary` | `10.21079/11681/50309` | blank_summary | 1/1/1 | 1.000/0.000/1.000 |
| `10.21079/11681/50309::authors` | `10.21079/11681/50309` | blank_summary | 1/1/1 | 1.000/1.000/1.000 |
| `10.21079/11681/50309::date` | `10.21079/11681/50309` | blank_summary | 1/1/1 | 1.000/1.000/1.000 |
| `10.1111/exsy.70341::summary` | `10.1111/exsy.70341` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.1111/exsy.70341::authors` | `10.1111/exsy.70341` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.1111/exsy.70341::date` | `10.1111/exsy.70341` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.63646/kpqm1958::summary` | `10.63646/kpqm1958` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.63646/kpqm1958::authors` | `10.63646/kpqm1958` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.63646/kpqm1958::date` | `10.63646/kpqm1958` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.21203/rs.3.rs-10012178/v1::summary` | `10.21203/rs.3.rs-10012178/v1` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.21203/rs.3.rs-10012178/v1::authors` | `10.21203/rs.3.rs-10012178/v1` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.21203/rs.3.rs-10012178/v1::date` | `10.21203/rs.3.rs-10012178/v1` | inject_summary_noise | 1/1/1 | 1.000/1.000/1.000 |
| `10.47576/2949-1894.2026.7.7.023::summary` | `10.47576/2949-1894.2026.7.7.023` | truncate_title | 1/1/1 | 1.000/1.000/1.000 |
| `10.47576/2949-1894.2026.7.7.023::authors` | `10.47576/2949-1894.2026.7.7.023` | truncate_title | 1/1/1 | 1.000/1.000/1.000 |
| `10.47576/2949-1894.2026.7.7.023::date` | `10.47576/2949-1894.2026.7.7.023` | truncate_title | 1/1/1 | 1.000/1.000/1.000 |
| `10.21203/rs.3.rs-9882260/v1::summary` | `10.21203/rs.3.rs-9882260/v1` | truncate_title | 1/1/1 | 1.000/1.000/1.000 |
| `10.21203/rs.3.rs-9882260/v1::authors` | `10.21203/rs.3.rs-9882260/v1` | truncate_title | 1/1/1 | 1.000/1.000/1.000 |
| `10.21203/rs.3.rs-9882260/v1::date` | `10.21203/rs.3.rs-9882260/v1` | truncate_title | 1/1/1 | 1.000/1.000/1.000 |
| `10.52060/juptik.v4i1.4318::summary` | `10.52060/juptik.v4i1.4318` | truncate_title | 1/1/1 | 1.000/0.000/1.000 |
| `10.52060/juptik.v4i1.4318::authors` | `10.52060/juptik.v4i1.4318` | truncate_title | 1/1/1 | 1.000/0.000/1.000 |
| `10.52060/juptik.v4i1.4318::date` | `10.52060/juptik.v4i1.4318` | truncate_title | 1/1/1 | 1.000/1.000/1.000 |
| `10.54254/2753-8818/2026.dl34055::summary` | `10.54254/2753-8818/2026.dl34055` | age_published_date | 1/1/1 | 1.000/1.000/1.000 |
| `10.54254/2753-8818/2026.dl34055::authors` | `10.54254/2753-8818/2026.dl34055` | age_published_date | 1/1/1 | 1.000/1.000/1.000 |
| `10.54254/2753-8818/2026.dl34055::date` | `10.54254/2753-8818/2026.dl34055` | age_published_date | 1/1/1 | 1.000/0.000/1.000 |
| `10.22214/ijraset.2026.82233::summary` | `10.22214/ijraset.2026.82233` | age_published_date | 1/1/1 | 1.000/1.000/1.000 |
| `10.22214/ijraset.2026.82233::authors` | `10.22214/ijraset.2026.82233` | age_published_date | 1/1/1 | 1.000/1.000/1.000 |
| `10.22214/ijraset.2026.82233::date` | `10.22214/ijraset.2026.82233` | age_published_date | 1/1/1 | 1.000/0.000/1.000 |
| `10.21203/rs.3.rs-9770645/v1::summary` | `10.21203/rs.3.rs-9770645/v1` | age_published_date | 1/1/1 | 1.000/1.000/1.000 |
| `10.21203/rs.3.rs-9770645/v1::authors` | `10.21203/rs.3.rs-9770645/v1` | age_published_date | 1/1/1 | 1.000/1.000/1.000 |
| `10.21203/rs.3.rs-9770645/v1::date` | `10.21203/rs.3.rs-9770645/v1` | age_published_date | 1/1/1 | 1.000/0.000/1.000 |
| `10.32473/flairs.39.1.141782::summary` | `10.32473/flairs.39.1.141782` | duplicate_rows | 1/1/1 | 1.000/1.000/1.000 |
| `10.32473/flairs.39.1.141782::authors` | `10.32473/flairs.39.1.141782` | duplicate_rows | 1/1/1 | 1.000/1.000/1.000 |
| `10.32473/flairs.39.1.141782::date` | `10.32473/flairs.39.1.141782` | duplicate_rows | 1/1/1 | 1.000/1.000/1.000 |
| `10.55041/isjem07213::summary` | `10.55041/isjem07213` | duplicate_rows | 1/1/1 | 1.000/1.000/1.000 |
| `10.55041/isjem07213::authors` | `10.55041/isjem07213` | duplicate_rows | 1/1/1 | 1.000/1.000/1.000 |
| `10.55041/isjem07213::date` | `10.55041/isjem07213` | duplicate_rows | 1/1/1 | 1.000/1.000/1.000 |

## Kết luận dựa trên bằng chứng

- Corruption làm retrieval hit rate thay đổi **-0.1250**; repair phục hồi **+0.1250** so với corrupted.
- Quan hệ nhân quả chỉ được chấp nhận vì các lần chạy dùng cùng hash test set và cấu hình trong manifest.
- Judge dùng heuristic fallback phải được diễn giải là proxy metric, không phải đánh giá độc lập của LLM.
