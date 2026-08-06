from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any, Iterable

import pandas as pd

from core.utils import normalize_whitespace
from ingestion.crossref import PaperRecord


CLEAN_COLUMNS = [
    "paper_id",
    "title",
    "summary",
    "authors",
    "categories",
    "primary_category",
    "published",
    "updated",
    "abs_url",
    "pdf_url",
    "comment",
    "authors_joined",
    "categories_joined",
    "summary_chars",
    "age_days",
    "text_for_embedding",
]


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return normalize_whitespace(str(value))


def _clean_list(values: Iterable[Any] | None) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values or []:
        cleaned = _clean_text(value)
        key = cleaned.casefold()
        if cleaned and key not in seen:
            result.append(cleaned)
            seen.add(key)
    return result


def _to_utc_timestamp(value: Any) -> pd.Timestamp | pd.NaT:
    return pd.to_datetime(value, errors="coerce", utc=True)


def _embedding_text(row: pd.Series) -> str:
    sections = [f"Title: {row['title']}", f"Summary: {row['summary']}"]
    if row["authors_joined"]:
        sections.append(f"Authors: {row['authors_joined']}")
    if row["categories_joined"]:
        sections.append(f"Categories: {row['categories_joined']}")
    return "\n".join(sections)


def build_clean_dataframe(records: list[PaperRecord], run_date: datetime) -> pd.DataFrame:
    """Normalize raw records into the stable dataframe consumed by indexing.

    Required fields are ``paper_id``, ``title``, ``summary`` and a parseable
    publication date. Duplicate IDs keep the most informative/newest record.
    Cleaning counts are exposed in ``df.attrs['cleaning_stats']`` for reports.
    """
    run_timestamp = pd.Timestamp(run_date)
    if run_timestamp.tzinfo is None:
        run_timestamp = run_timestamp.tz_localize(UTC)
    else:
        run_timestamp = run_timestamp.tz_convert(UTC)

    rows: list[dict[str, Any]] = []
    invalid_required = 0
    invalid_published = 0
    for record in records:
        row = asdict(record)
        row["paper_id"] = _clean_text(row["paper_id"]).lower()
        row["title"] = _clean_text(row["title"])
        row["summary"] = _clean_text(row["summary"])
        row["authors"] = _clean_list(row["authors"])
        row["categories"] = _clean_list(row["categories"])
        row["primary_category"] = _clean_text(row["primary_category"])
        if not row["primary_category"] and row["categories"]:
            row["primary_category"] = row["categories"][0]
        for field in ("abs_url", "pdf_url", "comment"):
            row[field] = _clean_text(row[field])

        if not row["paper_id"] or not row["title"] or not row["summary"]:
            invalid_required += 1
            continue

        published_ts = _to_utc_timestamp(row["published"])
        if pd.isna(published_ts):
            invalid_published += 1
            continue
        updated_ts = _to_utc_timestamp(row["updated"])
        if pd.isna(updated_ts):
            updated_ts = published_ts

        row["_published_ts"] = published_ts
        row["_updated_ts"] = updated_ts
        row["published"] = published_ts.date().isoformat()
        row["updated"] = updated_ts.isoformat().replace("+00:00", "Z")
        row["authors_joined"] = ", ".join(row["authors"])
        row["categories_joined"] = ", ".join(row["categories"])
        row["summary_chars"] = len(row["summary"])
        row["age_days"] = max(0, int((run_timestamp.normalize() - published_ts.normalize()).days))
        rows.append(row)

    if not rows:
        empty = pd.DataFrame(columns=CLEAN_COLUMNS)
        empty.attrs["cleaning_stats"] = {
            "raw_count": len(records),
            "clean_count": 0,
            "filtered_missing_required": invalid_required,
            "filtered_invalid_published": invalid_published,
            "duplicates_removed": 0,
        }
        return empty

    df = pd.DataFrame(rows)
    # Stable sort makes the duplicate rule deterministic: prefer longer
    # summaries, then the most recently updated record for each DOI.
    df = df.sort_values(
        ["paper_id", "summary_chars", "_updated_ts"],
        ascending=[True, False, False],
        kind="stable",
    )
    before_dedup = len(df)
    df = df.drop_duplicates(subset="paper_id", keep="first")
    duplicates_removed = before_dedup - len(df)

    df["text_for_embedding"] = df.apply(_embedding_text, axis=1)
    df = df.sort_values(["_published_ts", "paper_id"], ascending=[False, True], kind="stable")
    df = df[CLEAN_COLUMNS].reset_index(drop=True)
    df.attrs["cleaning_stats"] = {
        "raw_count": len(records),
        "clean_count": len(df),
        "filtered_missing_required": invalid_required,
        "filtered_invalid_published": invalid_published,
        "duplicates_removed": duplicates_removed,
    }
    return df
