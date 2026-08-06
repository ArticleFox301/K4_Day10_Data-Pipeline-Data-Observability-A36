# Chất lượng, độ mới, bằng chứng và báo cáo — hợp đồng đầu ra của mốc

## 1. Các artifact bắt buộc

Sau luồng baseline:

| Artifact | Đường dẫn bắt buộc | Bằng chứng cung cấp |
|---|---|---|
| Phản hồi API thô và các bản ghi đã parse | `data/raw/crossref_response.json`, `data/raw/crossref_records.json` | Nguồn gốc dữ liệu và đầu vào để chạy lại |
| Corpus đã làm sạch | `data/clean/papers_clean.csv`, `data/clean/papers_clean.json` | Dataset baseline chính xác đã sử dụng |
| Manifest/index vector | `data/embeddings/papers_embeddings.json`, `data/chroma/` | Corpus đã được lập chỉ mục và cấu hình embedding |
| Bộ đánh giá được cố định | `data/eval/test_set.json` | Đầu vào chung cho các lần thử nghiệm |
| Metrics baseline và câu trả lời theo từng câu hỏi | `data/results/baseline_metrics.json`, `data/results/baseline_answers.json` | Bằng chứng RAG tổng hợp và dữ liệu chi tiết để điều tra |
| Chất lượng và độ mới | `data/quality/baseline_quality_report.json`, `data/quality/freshness_report.json` | Bằng chứng về tình trạng dữ liệu |
| Báo cáo baseline | `data/reports/phase1_report.md` | Bản tổng hợp dễ đọc, có thể đối chiếu với artifact |

Sau luồng corruption/repair:

| Artifact | Đường dẫn bắt buộc | Bằng chứng cung cấp |
|---|---|---|
| Corpus bị làm hỏng và manifest vector | `data/clean/papers_clean_corrupted.{csv,json}`, `data/embeddings/papers_embeddings_corrupted.json` | Dataset chịu tác động chính xác đã sử dụng |
| Nhật ký corruption | `data/results/corruption_log.json` | Loại corruption, tham số, seed, ID bị ảnh hưởng và số lượng |
| Metrics và câu trả lời trên dữ liệu lỗi | `data/results/corrupted_metrics.json`, `data/results/corrupted_answers.json` | Ảnh hưởng sau khi dữ liệu bị làm hỏng |
| Quality/freshness của dữ liệu lỗi | `data/quality/corrupted_quality_report.json` và một file freshness JSON riêng cho trạng thái corrupted | Bằng chứng phát hiện lỗi |
| Corpus đã sửa và manifest vector | `data/clean/papers_clean_repaired.{csv,json}`, `data/embeddings/papers_embeddings_repaired.json` | Dataset phục hồi chính xác đã sử dụng |
| Metrics và câu trả lời sau sửa chữa | `data/results/repaired_metrics.json`, `data/results/repaired_answers.json` | Bằng chứng về mức độ phục hồi |
| Quality/freshness sau sửa chữa | `data/quality/repaired_quality_report.json` và một file freshness JSON riêng cho trạng thái repaired | Bằng chứng dữ liệu đã phục hồi |
| Báo cáo so sánh | `data/reports/corruption_report.md` | So sánh baseline → corrupted → repaired |

Để phép so sánh có đủ cơ sở, mỗi manifest của một lần chạy phải ghi lại hash của `test_set.json`, `top_k`, embedding model, tên collection, LLM provider/model, thời điểm chạy và random seed. Không được ghi đè các freshness report riêng của từng trạng thái.

## 2. Định nghĩa các tín hiệu

| Tín hiệu | Định nghĩa | Tiêu chí đạt |
|---|---|---|
| `row_count` | Số dòng của dataset tại công đoạn đang được quan sát | `> 0`; so sánh corrupted/repaired với baseline để phát hiện bản ghi bị mất |
| Null | Giá trị thiếu hoặc rỗng sau khi loại bỏ khoảng trắng. Các trường bắt buộc kiểm tra là `paper_id`, `title`; chất lượng summary được đo riêng | Số giá trị null của các trường bắt buộc `= 0` |
| Duplicate | Số lần xuất hiện lặp lại của `paper_id` khác null đã được chuẩn hóa, không tính lần xuất hiện đầu tiên | Số duplicate `= 0` |
| `age_days` | `(report_generated_at_utc - published_timestamp) / 86400`, được tính lại tại thời điểm tạo report | Hợp lệ và `<= freshness_threshold_days` |
| Timestamp nguồn | `published`, tức thời điểm xuất bản lấy từ Crossref | Parse được ở mọi dòng |

`generated_at_utc` là timestamp quan sát, không phải timestamp phản ánh độ mới của nguồn dữ liệu. Không được dùng thời gian sửa đổi file để đo độ mới của dữ liệu. Báo cáo cũng ghi timestamp nguồn mới nhất/cũ nhất, số lượng và tỷ lệ dòng stale, số timestamp không hợp lệ và ngưỡng freshness (mặc định là 180 ngày).

## 3. Báo cáo chứng minh dữ liệu xấu làm chất lượng RAG suy giảm

Phải sử dụng cùng một bộ test đã được cố định và cùng cấu hình cho baseline, corrupted và repaired. Báo cáo phải bao gồm:

1. Định danh thử nghiệm: hash của dataset/test set, model/cấu hình, seed và timestamp của từng lần chạy.
2. Bằng chứng về tác động chủ động: loại corruption, ID/số lượng document bị ảnh hưởng và các tín hiệu chất lượng trước/sau corruption.
3. Bảng RAG metrics tổng hợp: `retrieval_hit_rate`, `mean_token_f1`, `judge_accuracy`, `mean_judge_score`; thể hiện delta corrupted trừ baseline và repaired trừ corrupted.
4. Bằng chứng theo từng câu hỏi: ID câu hỏi, document kỳ vọng, corruption ảnh hưởng tới document đó, ID được retrieval trước/sau, câu trả lời trước/sau và delta metrics.
5. Chuỗi nhân quả được artifact hỗ trợ: corruption → quality/freshness báo lỗi → retrieval miss hoặc context suy giảm → chất lượng câu trả lời suy giảm.
6. Xác minh repair: tín hiệu chất lượng quay về gần baseline và RAG metrics phục hồi. Nếu metrics không thay đổi, phải ghi “chưa chứng minh được tác động”; không được kết luận rằng chất lượng đã suy giảm.

Kết quả tối thiểu đủ sức thuyết phục là: ít nhất một tín hiệu thất bại do corruption gây ra, đi kèm một delta RAG âm trên bộ test được kiểm soát, sau đó các chỉ số phục hồi khi dữ liệu được dựng lại từ nguồn raw. Khi bộ đánh giá đủ lớn, nên bổ sung khoảng tin cậy bootstrap hoặc kiểm định ý nghĩa thống kê theo cặp.
