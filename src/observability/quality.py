from __future__ import annotations

from typing import Any
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from core.config import Settings
from core.utils import write_json


SUMMARY_MIN_CHARS = 80


def _hashable(value: Any) -> Any:
    """Convert nested containers so pandas can compare whole rows safely."""
    if isinstance(value, list):
        return tuple(_hashable(item) for item in value)
    if isinstance(value, dict):
        return tuple(sorted((str(key), _hashable(item)) for key, item in value.items()))
    if isinstance(value, set):
        return tuple(sorted(_hashable(item) for item in value))
    return value


def _check(name: str, dimension: str, value: Any, expectation: str, passed: bool) -> dict[str, Any]:
    return {
        "name": name,
        "dimension": dimension,
        "value": value,
        "expectation": expectation,
        "passed": bool(passed),
    }


def run_data_quality_checks(df: pd.DataFrame, settings: Settings, report_name: str) -> dict[str, Any]:
    """Run auditable volume, completeness, uniqueness, validity and freshness checks."""
    total_rows = int(len(df))
    paper_id = df.get("paper_id", pd.Series(index=df.index, dtype="object"))
    title = df.get("title", pd.Series(index=df.index, dtype="object"))
    summary = df.get("summary", pd.Series(index=df.index, dtype="object"))
    age_days = pd.to_numeric(df.get("age_days", pd.Series(index=df.index, dtype="float64")), errors="coerce")

    id_nulls = int((paper_id.isna() | paper_id.fillna("").astype(str).str.strip().eq("")).sum())
    title_nulls = int((title.isna() | title.fillna("").astype(str).str.strip().eq("")).sum())
    normalized_ids = paper_id.fillna("").astype(str).str.strip()
    duplicate_ids = int(normalized_ids[normalized_ids.ne("")].duplicated().sum())
    # Clean data intentionally keeps authors/categories as lists. Native
    # ``DataFrame.duplicated`` cannot hash list values, so normalize nested
    # containers only for the row-level comparison.
    duplicate_rows = int(df.map(_hashable).duplicated().sum())
    summary_missing = int((summary.isna() | summary.fillna("").astype(str).str.strip().eq("")).sum())
    short_summaries = int(summary.fillna("").astype(str).str.strip().str.len().between(1, SUMMARY_MIN_CHARS - 1).sum())
    invalid_age_rows = int(age_days.isna().sum())
    stale_rows = int(age_days.gt(settings.freshness_threshold_days).sum())

    checks = [
        _check("row_count", "volume", total_rows, "> 0", total_rows > 0),
        _check("paper_id_null_count", "completeness", id_nulls, "= 0", id_nulls == 0),
        _check("paper_id_unique", "uniqueness", duplicate_ids == 0, "= true", duplicate_ids == 0),
        _check("title_null_count", "completeness", title_nulls, "= 0", title_nulls == 0),
        _check("summary_null_count", "completeness", summary_missing, "= 0", summary_missing == 0),
        _check("duplicate_paper_id_count", "uniqueness", duplicate_ids, "= 0", duplicate_ids == 0),
        _check("duplicate_row_count", "uniqueness", duplicate_rows, "= 0", duplicate_rows == 0),
        _check("short_nonempty_summary_count", "validity", short_summaries, f"= 0 (non-empty summary >= {SUMMARY_MIN_CHARS} chars)", short_summaries == 0),
        _check("invalid_age_days_count", "validity", invalid_age_rows, "= 0", invalid_age_rows == 0),
        _check("stale_row_count", "freshness", stale_rows, f"= 0 (age_days <= {settings.freshness_threshold_days})", stale_rows == 0),
    ]
    payload = {
        "report_name": report_name,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "dataset_rows": total_rows,
        "passed": all(item["passed"] for item in checks),
        "checks_passed": sum(item["passed"] for item in checks),
        "checks_total": len(checks),
        "checks": checks,
    }
    write_json(settings.paths.quality_dir / f"{report_name}_quality_report.json", payload)
    return payload


def build_freshness_report(df: pd.DataFrame, settings: Settings, report_path) -> dict[str, Any]:
    """Summarize source timestamps and age-based freshness evidence."""
    generated_at = datetime.now(UTC)
    published = pd.to_datetime(
        df.get("published", pd.Series(index=df.index, dtype="object")), errors="coerce", utc=True
    )
    age_days = pd.to_numeric(
        df.get("age_days", pd.Series(index=df.index, dtype="float64")), errors="coerce"
    )
    valid = published.notna()
    valid_age = age_days.notna() & age_days.ge(0)
    stale = valid_age & age_days.gt(settings.freshness_threshold_days)
    invalid_rows = int((~valid).sum())
    invalid_age_rows = int((~valid_age).sum())
    latest = published[valid].max() if valid.any() else None
    oldest = published[valid].min() if valid.any() else None
    total_rows = int(len(df))
    stale_rows = int(stale.sum())
    payload = {
        "generated_at_utc": generated_at.isoformat(),
        "source_timestamp_column": "published",
        "freshness_input_columns": ["published", "age_days"],
        "source_timestamp_semantics": "published is the Crossref publication date; age_days is supplied by the cleaned dataset and drives the stale check",
        "freshness_threshold_days": settings.freshness_threshold_days,
        "latest_source_timestamp": latest.isoformat() if latest is not None else None,
        "oldest_source_timestamp": oldest.isoformat() if oldest is not None else None,
        # Backwards-compatible names documented by the starter.
        "latest_published": latest.isoformat() if latest is not None else None,
        "oldest_published": oldest.isoformat() if oldest is not None else None,
        "latest_age_days": round(float(age_days[valid_age].min()), 2) if valid_age.any() else None,
        "oldest_age_days": round(float(age_days[valid_age].max()), 2) if valid_age.any() else None,
        "stale_rows": stale_rows,
        "invalid_timestamp_rows": invalid_rows,
        "invalid_age_days_rows": invalid_age_rows,
        "total_rows": total_rows,
        "stale_ratio": round(stale_rows / total_rows, 6) if total_rows else None,
        "is_fresh": total_rows > 0 and invalid_rows == 0 and invalid_age_rows == 0 and stale_rows == 0,
    }
    write_json(Path(report_path), payload)
    return payload
