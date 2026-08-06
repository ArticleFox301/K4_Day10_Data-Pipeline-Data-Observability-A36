from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from observability.quality import run_data_quality_checks


def test_quality_checks_support_list_columns(monkeypatch):
    df = pd.DataFrame(
        [
            {
                "paper_id": "10.1/example",
                "title": "Example",
                "summary": "A" * 100,
                "authors": ["Ada Lovelace"],
                "categories": ["AI", "RAG"],
                "age_days": 10,
            }
        ]
    )
    settings = SimpleNamespace(
        freshness_threshold_days=180,
        paths=SimpleNamespace(quality_dir=Path("quality")),
    )
    written = {}
    monkeypatch.setattr(
        "observability.quality.write_json",
        lambda path, payload: written.update(path=path, payload=payload),
    )

    result = run_data_quality_checks(df, settings, "baseline")

    duplicate_check = next(item for item in result["checks"] if item["name"] == "duplicate_row_count")
    assert duplicate_check["value"] == 0
    assert duplicate_check["passed"] is True
    assert written["path"] == Path("quality/baseline_quality_report.json")
