from datetime import UTC, datetime

from ingestion.cleaning import CLEAN_COLUMNS, build_clean_dataframe
from ingestion.crossref import PaperRecord


def _record(**overrides):
    values = {
        "paper_id": "10.1/example",
        "title": "  Example   paper ",
        "summary": " A useful   abstract. ",
        "authors": [" Ada Lovelace ", "ada lovelace", ""],
        "categories": [" AI ", "AI", "RAG"],
        "primary_category": "",
        "published": "2025-01-01",
        "updated": "2025-01-02T10:00:00Z",
        "abs_url": " https://doi.org/10.1/example ",
        "pdf_url": "",
        "comment": "",
    }
    values.update(overrides)
    return PaperRecord(**values)


def test_build_clean_dataframe_normalizes_schema_and_helpers():
    df = build_clean_dataframe([_record()], datetime(2025, 1, 11, tzinfo=UTC))

    assert list(df.columns) == CLEAN_COLUMNS
    assert len(df) == 1
    row = df.iloc[0]
    assert row["title"] == "Example paper"
    assert row["authors"] == ["Ada Lovelace"]
    assert row["categories"] == ["AI", "RAG"]
    assert row["primary_category"] == "AI"
    assert row["age_days"] == 10
    assert row["summary_chars"] == len("A useful abstract.")
    assert "Title: Example paper" in row["text_for_embedding"]
    assert "Summary: A useful abstract." in row["text_for_embedding"]


def test_build_clean_dataframe_filters_invalid_and_deduplicates():
    records = [
        _record(summary="short"),
        _record(summary="A much longer and more useful abstract."),
        _record(paper_id="", title="invalid"),
        _record(paper_id="10.1/bad-date", published="not-a-date"),
    ]

    df = build_clean_dataframe(records, datetime(2025, 1, 11, tzinfo=UTC))

    assert len(df) == 1
    assert df.iloc[0]["summary"] == "A much longer and more useful abstract."
    assert df.attrs["cleaning_stats"] == {
        "raw_count": 4,
        "clean_count": 1,
        "filtered_missing_required": 1,
        "filtered_invalid_published": 1,
        "duplicates_removed": 1,
    }


def test_build_clean_dataframe_handles_empty_input():
    df = build_clean_dataframe([], datetime(2025, 1, 11, tzinfo=UTC))

    assert df.empty
    assert list(df.columns) == CLEAN_COLUMNS
