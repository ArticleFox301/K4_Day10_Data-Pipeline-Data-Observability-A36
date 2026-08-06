from __future__ import annotations

from typing import Any

from core.utils import write_text


METRICS = ("retrieval_hit_rate", "mean_token_f1", "judge_accuracy", "mean_judge_score")


def _fmt(value: Any) -> str:
    return "N/A" if value is None else f"{value:.4f}" if isinstance(value, float) else str(value)


def _quality_table(quality: dict[str, Any]) -> list[str]:
    rows = ["| Tín hiệu | Chiều chất lượng | Giá trị | Kỳ vọng | Trạng thái |", "|---|---|---:|---|---|"]
    for item in quality.get("checks", []):
        rows.append(
            f"| {item['name']} | {item['dimension']} | {_fmt(item['value'])} | "
            f"{item['expectation']} | {'ĐẠT' if item['passed'] else 'KHÔNG ĐẠT'} |"
        )
    return rows


def _evaluator_note(metrics: dict[str, Any]) -> str:
    evaluator = metrics.get("evaluator", {})
    mode = evaluator.get("mode", "không xác định")
    fallback = evaluator.get("fallback_samples", "N/A")
    total = evaluator.get("total_samples", metrics.get("samples", "N/A"))
    return f"Chế độ evaluator: `{mode}`; heuristic fallback: `{fallback}/{total}` mẫu."


def generate_phase1_report(
    report_path,
    source_summary: dict[str, Any],
    metrics: dict[str, Any],
    quality: dict[str, Any],
    freshness: dict[str, Any],
) -> None:
    """Tạo báo cáo baseline trực tiếp từ artifact của pipeline."""
    lines = [
        "# Báo cáo baseline: chất lượng dữ liệu và RAG", "",
        "> Báo cáo được sinh từ artifact; N/A nghĩa là chưa có bằng chứng.", "",
        "## Bằng chứng nguồn dữ liệu", "",
    ]
    lines += [f"- `{key}`: {_fmt(value)}" for key, value in source_summary.items()]
    lines += ["", "## Kết quả RAG baseline", "", "| Metric | Giá trị |", "|---|---:|"]
    lines += [f"| `{metric}` | {_fmt(metrics.get(metric))} |" for metric in METRICS]
    lines += ["", f"> {_evaluator_note(metrics)}"]
    lines += ["", "## Chất lượng dữ liệu", ""] + _quality_table(quality)
    lines += [
        "", "## Bằng chứng freshness", "",
        f"- Timestamp nguồn: `{freshness.get('source_timestamp_column', 'published')}`",
        f"- Đầu vào freshness: `{freshness.get('freshness_input_columns', ['published', 'age_days'])}`",
        f"- Thời điểm tạo báo cáo (UTC): `{freshness.get('generated_at_utc', 'N/A')}`",
        f"- Timestamp nguồn mới nhất: `{freshness.get('latest_source_timestamp', freshness.get('latest_published', 'N/A'))}`",
        f"- Timestamp nguồn cũ nhất: `{freshness.get('oldest_source_timestamp', freshness.get('oldest_published', 'N/A'))}`",
        f"- Ngưỡng: `{freshness.get('freshness_threshold_days', 'N/A')}` ngày",
        f"- Số dòng stale/không hợp lệ/tổng: `{freshness.get('stale_rows', 'N/A')}` / `{freshness.get('invalid_timestamp_rows', 'N/A')}` / `{freshness.get('total_rows', 'N/A')}`",
        f"- Trạng thái: `{'FRESH' if freshness.get('is_fresh') else 'STALE_OR_UNKNOWN'}`", "",
    ]
    write_text(report_path, "\n".join(lines))


def _affected_actions(corruption_log: dict[str, Any]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for event in corruption_log.get("events", []):
        for paper_id in event.get("paper_ids", []):
            result.setdefault(str(paper_id), []).append(str(event.get("action", "unknown")))
    return result


def _question_evidence(
    baseline_answers: list[dict[str, Any]],
    corrupted_answers: list[dict[str, Any]],
    repaired_answers: list[dict[str, Any]],
    corruption_log: dict[str, Any],
) -> list[str]:
    corrupted_by_id = {item["id"]: item for item in corrupted_answers}
    repaired_by_id = {item["id"]: item for item in repaired_answers}
    actions = _affected_actions(corruption_log)
    rows = [
        "| Câu hỏi | Document kỳ vọng | Corruption | Hit B/C/R | Token F1 B/C/R |",
        "|---|---|---|---|---|",
    ]
    for baseline in baseline_answers:
        corrupted = corrupted_by_id.get(baseline["id"])
        repaired = repaired_by_id.get(baseline["id"])
        if not corrupted or not repaired:
            continue
        doc_ids = [str(value) for value in baseline.get("ground_truth_doc_ids", [])]
        applied = sorted({action for doc_id in doc_ids for action in actions.get(doc_id, [])})
        degraded = (
            corrupted.get("retrieval_hit") != baseline.get("retrieval_hit")
            or corrupted.get("token_f1", 0) < baseline.get("token_f1", 0)
        )
        if not applied and not degraded:
            continue
        hits = "/".join("1" if item.get("retrieval_hit") else "0" for item in (baseline, corrupted, repaired))
        f1 = "/".join(f"{item.get('token_f1', 0):.3f}" for item in (baseline, corrupted, repaired))
        rows.append(
            f"| `{baseline['id']}` | `{', '.join(doc_ids)}` | {', '.join(applied) or 'không ánh xạ'} | {hits} | {f1} |"
        )
    return rows if len(rows) > 2 else rows + ["| Không có case suy giảm được ánh xạ | N/A | N/A | N/A | N/A |"]


def generate_corruption_report(
    report_path,
    baseline_metrics: dict[str, Any],
    corrupted_metrics: dict[str, Any],
    repaired_metrics: dict[str, Any],
    corrupted_quality: dict[str, Any],
    repaired_quality: dict[str, Any],
    corrupted_freshness: dict[str, Any],
    repaired_freshness: dict[str, Any],
    baseline_answers: list[dict[str, Any]] | None = None,
    corrupted_answers: list[dict[str, Any]] | None = None,
    repaired_answers: list[dict[str, Any]] | None = None,
    corruption_log: dict[str, Any] | None = None,
    experiment_manifest: dict[str, Any] | None = None,
) -> None:
    """Tạo báo cáo bằng chứng so sánh baseline/corrupted/repaired."""
    states = {"Baseline": baseline_metrics, "Corrupted": corrupted_metrics, "Repaired": repaired_metrics}
    lines = [
        "# Báo cáo bằng chứng: tác động của dữ liệu lỗi lên RAG", "",
        "> Ba trạng thái phải dùng cùng test set, top-k, embedding model và cấu hình LLM.", "",
        "## Định danh thử nghiệm", "",
        f"- Test-set SHA-256: `{(experiment_manifest or {}).get('test_set_sha256', 'N/A')}`",
        f"- Retrieval top-k: `{(experiment_manifest or {}).get('top_k', 'N/A')}`",
        f"- Embedding model: `{(experiment_manifest or {}).get('embedding_model', 'N/A')}`",
        f"- LLM: `{(experiment_manifest or {}).get('llm_provider', 'N/A')}/{(experiment_manifest or {}).get('llm_model', 'N/A')}`",
        "", "## So sánh RAG metrics", "",
        "| Metric | Baseline | Corrupted | Repaired | Delta corruption | Mức phục hồi |", "|---|---:|---:|---:|---:|---:|",
    ]
    for metric in METRICS:
        b, c, r = (states[s].get(metric) for s in ("Baseline", "Corrupted", "Repaired"))
        delta = c - b if isinstance(b, (int, float)) and isinstance(c, (int, float)) else None
        recovery = r - c if isinstance(r, (int, float)) and isinstance(c, (int, float)) else None
        lines.append(f"| `{metric}` | {_fmt(b)} | {_fmt(c)} | {_fmt(r)} | {_fmt(delta)} | {_fmt(recovery)} |")
    lines += ["", "### Trạng thái evaluator", ""]
    for name, metrics in states.items():
        lines.append(f"- {name}: {_evaluator_note(metrics)}")
    lines += [
        "", "## Tín hiệu dữ liệu quan sát được", "",
        "| Trạng thái | Số dòng | Quality checks | Dòng stale | Timestamp lỗi | Fresh? |", "|---|---:|---:|---:|---:|---|",
    ]
    for name, quality, freshness in (("Corrupted", corrupted_quality, corrupted_freshness), ("Repaired", repaired_quality, repaired_freshness)):
        lines.append(f"| {name} | {_fmt(quality.get('dataset_rows'))} | {quality.get('checks_passed', 'N/A')}/{quality.get('checks_total', 'N/A')} | {_fmt(freshness.get('stale_rows'))} | {_fmt(freshness.get('invalid_timestamp_rows'))} | {'có' if freshness.get('is_fresh') else 'không'} |")
    if baseline_answers is not None and corrupted_answers is not None and repaired_answers is not None:
        lines += ["", "## Bằng chứng theo từng câu hỏi", ""]
        lines += _question_evidence(baseline_answers, corrupted_answers, repaired_answers, corruption_log or {})
    hit_b, hit_c, hit_r = (baseline_metrics.get("retrieval_hit_rate"), corrupted_metrics.get("retrieval_hit_rate"), repaired_metrics.get("retrieval_hit_rate"))
    lines += ["", "## Kết luận dựa trên bằng chứng", ""]
    if all(isinstance(v, (int, float)) for v in (hit_b, hit_c, hit_r)) and hit_c < hit_b:
        lines.append(f"- Corruption làm retrieval hit rate thay đổi **{hit_c-hit_b:+.4f}**; repair phục hồi **{hit_r-hit_c:+.4f}** so với corrupted.")
    else:
        lines.append("- Chưa chứng minh được tác động âm lên retrieval hit rate từ các metrics hiện có.")
    lines += [
        "- Quan hệ nhân quả chỉ được chấp nhận vì các lần chạy dùng cùng hash test set và cấu hình trong manifest.",
        "- Judge dùng heuristic fallback phải được diễn giải là proxy metric, không phải đánh giá độc lập của LLM.", "",
    ]
    write_text(report_path, "\n".join(lines))
