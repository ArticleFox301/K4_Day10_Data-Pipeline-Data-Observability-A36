from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from core.utils import write_json


REQUIRED_COLUMNS = {
    "paper_id",
    "title",
    "summary",
    "published",
    "age_days",
    "authors_joined",
    "categories_joined",
    "text_for_embedding",
}


def _embedding_text(row: pd.Series) -> str:
    sections = [f"Title: {row['title']}", f"Summary: {row['summary']}"]
    if str(row.get("authors_joined", "")).strip():
        sections.append(f"Authors: {row['authors_joined']}")
    if str(row.get("categories_joined", "")).strip():
        sections.append(f"Categories: {row['categories_joined']}")
    return "\n".join(sections)


def _event(action: str, paper_ids: list[str], **details: Any) -> dict[str, Any]:
    return {"action": action, "count": len(paper_ids), "paper_ids": paper_ids, **details}


def corrupt_clean_dataframe(df: pd.DataFrame, output_log_path) -> pd.DataFrame:
    """Create a deterministic, auditable mixture of realistic data defects.

    The input baseline is never mutated. Corruptions intentionally affect
    volume, completeness, semantic text, validity, freshness and uniqueness
    so downstream quality and retrieval changes can be measured.
    """
    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(f"Cannot corrupt dataframe; missing required columns: {sorted(missing)}")
    if len(df) < 8:
        raise ValueError(f"Need at least 8 clean records for corruption scenarios; got {len(df)}.")

    corrupted = df.copy(deep=True).reset_index(drop=True)
    published = pd.to_datetime(corrupted["published"], errors="coerce", utc=True)
    order = published.sort_values(ascending=False, na_position="last").index.tolist()
    events: list[dict[str, Any]] = []

    # 1. Remove recent documents to create measurable retrieval misses and a
    # volume/freshness shift. Use a stable proportion for different datasets.
    drop_count = max(1, min(3, round(len(corrupted) * 0.125)))
    drop_indices = order[:drop_count]
    dropped_ids = corrupted.loc[drop_indices, "paper_id"].astype(str).tolist()
    corrupted = corrupted.drop(index=drop_indices).reset_index(drop=True)
    events.append(_event("drop_latest_records", dropped_ids, rule="latest published first"))

    # Allocate non-overlapping records in stable dataframe order.
    available = list(corrupted.index)
    per_action = max(1, min(3, len(available) // 7))
    cursor = 0

    blank_indices = available[cursor : cursor + per_action]
    cursor += per_action
    blank_ids = corrupted.loc[blank_indices, "paper_id"].astype(str).tolist()
    corrupted.loc[blank_indices, "summary"] = ""
    if "summary_chars" in corrupted:
        corrupted.loc[blank_indices, "summary_chars"] = 0
    events.append(_event("blank_summary", blank_ids, value=""))

    noise_indices = available[cursor : cursor + per_action]
    cursor += per_action
    noise_ids = corrupted.loc[noise_indices, "paper_id"].astype(str).tolist()
    corrupted.loc[noise_indices, "summary"] = (
        corrupted.loc[noise_indices, "summary"].astype(str)
        + " CORRUPTED_NOISE token token unrelated_payload_9999"
    )
    if "summary_chars" in corrupted:
        corrupted.loc[noise_indices, "summary_chars"] = corrupted.loc[noise_indices, "summary"].str.len()
    events.append(_event("inject_summary_noise", noise_ids, marker="CORRUPTED_NOISE"))

    truncate_indices = available[cursor : cursor + per_action]
    cursor += per_action
    truncate_ids = corrupted.loc[truncate_indices, "paper_id"].astype(str).tolist()
    old_titles = corrupted.loc[truncate_indices, "title"].astype(str).tolist()
    corrupted.loc[truncate_indices, "title"] = corrupted.loc[truncate_indices, "title"].astype(str).str.slice(0, 18)
    events.append(
        _event(
            "truncate_title",
            truncate_ids,
            max_chars=18,
            original_titles=old_titles,
        )
    )

    stale_indices = available[cursor : cursor + per_action]
    cursor += per_action
    stale_ids = corrupted.loc[stale_indices, "paper_id"].astype(str).tolist()
    stale_dates = pd.to_datetime(corrupted.loc[stale_indices, "published"], errors="coerce", utc=True)
    corrupted.loc[stale_indices, "published"] = (
        stale_dates - pd.Timedelta(days=730)
    ).dt.date.astype(str).values
    corrupted.loc[stale_indices, "age_days"] = (
        pd.to_numeric(corrupted.loc[stale_indices, "age_days"], errors="coerce").fillna(0).astype(int)
        + 730
    ).values
    events.append(_event("age_published_date", stale_ids, days_added=730))

    # Duplicate rows last, after content mutations, so row-level and ID-level
    # uniqueness checks both observe the defect.
    duplicate_indices = available[cursor : cursor + min(2, per_action)]
    duplicate_ids = corrupted.loc[duplicate_indices, "paper_id"].astype(str).tolist()
    duplicates = corrupted.loc[duplicate_indices].copy(deep=True)
    corrupted = pd.concat([corrupted, duplicates], ignore_index=True)
    events.append(_event("duplicate_rows", duplicate_ids, copies_per_record=1))

    corrupted["text_for_embedding"] = corrupted.apply(_embedding_text, axis=1)
    payload = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "strategy": "deterministic fixed-order corruption; no random seed required",
        "baseline_rows": int(len(df)),
        "corrupted_rows": int(len(corrupted)),
        "events": events,
    }
    write_json(Path(output_log_path), payload)
    corrupted.attrs["corruption_log"] = payload
    return corrupted
