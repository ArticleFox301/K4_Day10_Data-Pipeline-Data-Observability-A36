from __future__ import annotations

from typing import Any

from core.utils import write_text


METRICS = ("retrieval_hit_rate", "mean_token_f1", "judge_accuracy", "mean_judge_score")


def _fmt(value: Any) -> str:
    return "N/A" if value is None else f"{value:.4f}" if isinstance(value, float) else str(value)


def _quality_table(quality: dict[str, Any]) -> list[str]:
    rows = ["| Signal | Dimension | Value | Expectation | Status |", "|---|---|---:|---|---|"]
    for item in quality.get("checks", []):
        rows.append(f"| {item['name']} | {item['dimension']} | {_fmt(item['value'])} | {item['expectation']} | {'PASS' if item['passed'] else 'FAIL'} |")
    return rows


def generate_phase1_report(
    report_path,
    source_summary: dict[str, Any],
    metrics: dict[str, Any],
    quality: dict[str, Any],
    freshness: dict[str, Any],
) -> None:
    """TODO(student): viet markdown report cho baseline phase.

    Pseudo-code:
    1. Gom source summary.
    2. In metrics retrieval/evaluation.
    3. In data quality va freshness.
    4. Ghi markdown vao report_path.
    """
    lines = [
        "# Baseline data quality and RAG report", "",
        "> This report is generated from pipeline artifacts; N/A means evidence was not provided.", "",
        "## Source evidence", "",
    ]
    lines += [f"- `{key}`: {_fmt(value)}" for key, value in source_summary.items()]
    lines += ["", "## RAG baseline", "", "| Metric | Value |", "|---|---:|"]
    lines += [f"| `{metric}` | {_fmt(metrics.get(metric))} |" for metric in METRICS]
    lines += ["", "## Data quality", ""] + _quality_table(quality)
    lines += ["", "## Freshness evidence", "",
              f"- Source timestamp: `{freshness.get('source_timestamp_column', 'published')}`",
              f"- Generated at (UTC): `{freshness.get('generated_at_utc', 'N/A')}`",
              f"- Latest source timestamp: `{freshness.get('latest_source_timestamp', freshness.get('latest_published', 'N/A'))}`",
              f"- Oldest source timestamp: `{freshness.get('oldest_source_timestamp', freshness.get('oldest_published', 'N/A'))}`",
              f"- Threshold: `{freshness.get('freshness_threshold_days', 'N/A')}` days",
              f"- Stale/invalid/total rows: `{freshness.get('stale_rows', 'N/A')}` / `{freshness.get('invalid_timestamp_rows', 'N/A')}` / `{freshness.get('total_rows', 'N/A')}`",
              f"- Status: `{'FRESH' if freshness.get('is_fresh') else 'STALE_OR_UNKNOWN'}`", ""]
    write_text(report_path, "\n".join(lines))


def generate_corruption_report(
    report_path,
    baseline_metrics: dict[str, Any],
    corrupted_metrics: dict[str, Any],
    repaired_metrics: dict[str, Any],
    corrupted_quality: dict[str, Any],
    repaired_quality: dict[str, Any],
    corrupted_freshness: dict[str, Any],
    repaired_freshness: dict[str, Any],
) -> None:
    """TODO(student): viet markdown report so sanh baseline/corrupted/repaired."""
    states = {"Baseline": baseline_metrics, "Corrupted": corrupted_metrics, "Repaired": repaired_metrics}
    lines = ["# Evidence report: data corruption impact on RAG", "",
             "> Valid comparison requires the same evaluation set, retrieval top-k, embedding model and LLM settings in all three states.", "",
             "## RAG metric comparison", "",
             "| Metric | Baseline | Corrupted | Repaired | Corruption delta | Recovery |", "|---|---:|---:|---:|---:|---:|"]
    for metric in METRICS:
        b, c, r = (states[s].get(metric) for s in ("Baseline", "Corrupted", "Repaired"))
        delta = c - b if isinstance(b, (int, float)) and isinstance(c, (int, float)) else None
        recovery = r - c if isinstance(r, (int, float)) and isinstance(c, (int, float)) else None
        lines.append(f"| `{metric}` | {_fmt(b)} | {_fmt(c)} | {_fmt(r)} | {_fmt(delta)} | {_fmt(recovery)} |")
    lines += ["", "## Observable data signals", "",
              "| State | Rows | Quality checks | Stale rows | Invalid timestamps | Fresh? |", "|---|---:|---:|---:|---:|---|"]
    for name, quality, freshness in (("Corrupted", corrupted_quality, corrupted_freshness), ("Repaired", repaired_quality, repaired_freshness)):
        lines.append(f"| {name} | {_fmt(quality.get('dataset_rows'))} | {quality.get('checks_passed', 'N/A')}/{quality.get('checks_total', 'N/A')} | {_fmt(freshness.get('stale_rows'))} | {_fmt(freshness.get('invalid_timestamp_rows'))} | {'yes' if freshness.get('is_fresh') else 'no'} |")
    hit_b, hit_c, hit_r = (baseline_metrics.get("retrieval_hit_rate"), corrupted_metrics.get("retrieval_hit_rate"), repaired_metrics.get("retrieval_hit_rate"))
    lines += ["", "## Evidence-based conclusion", ""]
    if all(isinstance(v, (int, float)) for v in (hit_b, hit_c, hit_r)):
        lines.append(f"- Corruption changed retrieval hit rate by **{hit_c-hit_b:+.4f}**; repair changed it from corrupted by **{hit_r-hit_c:+.4f}**.")
    else:
        lines.append("- Retrieval impact is not proven because one or more required metric artifacts are missing.")
    lines += ["- Treat association as causal only when all three runs use the identical test-set artifact and configuration.",
              "- Inspect per-question answer artifacts to connect each missing/duplicated/stale document to retrieval misses and answer degradation.", ""]
    write_text(report_path, "\n".join(lines))
