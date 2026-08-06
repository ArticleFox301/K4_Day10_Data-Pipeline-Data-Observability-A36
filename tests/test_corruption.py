import json

import pandas as pd

from ingestion.corruption import corrupt_clean_dataframe


def _baseline_dataframe(rows: int = 24) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "paper_id": f"10.1/paper-{index:02d}",
                "title": f"A complete paper title number {index}",
                "summary": f"A meaningful baseline summary for paper {index}. " + "detail " * 15,
                "authors": [f"Author {index}"],
                "categories": ["AI"],
                "primary_category": "AI",
                "published": f"2026-07-{index + 1:02d}",
                "updated": f"2026-07-{index + 1:02d}T00:00:00Z",
                "abs_url": f"https://doi.org/10.1/paper-{index:02d}",
                "pdf_url": "",
                "comment": "",
                "authors_joined": f"Author {index}",
                "categories_joined": "AI",
                "summary_chars": 150,
                "age_days": 30 - index,
                "text_for_embedding": f"Title: A complete paper title number {index}\nSummary: baseline",
            }
            for index in range(rows)
        ]
    )


def test_corruption_is_auditable_and_does_not_mutate_baseline(tmp_path):
    baseline = _baseline_dataframe()
    original = baseline.copy(deep=True)
    log_path = tmp_path / "corruption.json"

    corrupted = corrupt_clean_dataframe(baseline, log_path)

    pd.testing.assert_frame_equal(baseline, original)
    log = json.loads(log_path.read_text(encoding="utf-8"))
    actions = {event["action"]: event for event in log["events"]}
    assert set(actions) == {
        "drop_latest_records",
        "blank_summary",
        "inject_summary_noise",
        "truncate_title",
        "age_published_date",
        "duplicate_rows",
    }
    assert log["baseline_rows"] == 24
    assert log["corrupted_rows"] == len(corrupted)
    assert corrupted["paper_id"].duplicated().any()
    assert corrupted["summary"].eq("").any()
    assert corrupted["summary"].str.contains("CORRUPTED_NOISE").any()
    assert corrupted["age_days"].gt(180).any()
    blank_ids = actions["blank_summary"]["paper_ids"]
    blank_rows = corrupted[corrupted["paper_id"].isin(blank_ids)]
    assert blank_rows["text_for_embedding"].str.contains("\nSummary: \n", regex=False).all()


def test_corruption_rejects_too_small_dataset(tmp_path):
    baseline = _baseline_dataframe(rows=7)

    try:
        corrupt_clean_dataframe(baseline, tmp_path / "log.json")
    except ValueError as exc:
        assert "at least 8" in str(exc)
    else:
        raise AssertionError("Expected a small dataset to be rejected.")
