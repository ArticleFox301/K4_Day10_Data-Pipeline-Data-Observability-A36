from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from pipelines import phase1


def test_phase1_orchestrates_baseline_from_existing_snapshot(monkeypatch):
    paths = SimpleNamespace(
        raw_api_response=Path("raw-response.json"),
        raw_records_json=Path("data/raw/crossref_records.json"),
        clean_csv=Path("clean.csv"),
        clean_json=Path("clean.json"),
        embeddings_json=Path("embeddings.json"),
        eval_testset=Path("missing-test-set.json"),
        baseline_metrics=Path("metrics.json"),
        baseline_answers=Path("answers.json"),
        quality_dir=Path("quality"),
        freshness_report=Path("freshness.json"),
        baseline_report=Path("report.md"),
        baseline_manifest=Path("baseline-manifest.json"),
        project_dir=Path("."),
    )
    settings = SimpleNamespace(
        refresh_source=False,
        refresh_test_set=False,
        paths=paths,
        source_api="Crossref REST API",
        source_query="query",
        source_filter="filter",
        embedding_model="model",
        top_k=4,
        llm_provider="test",
        model_name="test-model",
    )
    records = [object()]
    clean_df = pd.DataFrame([{"paper_id": "10.1/example"}])
    clean_df.attrs["cleaning_stats"] = {"raw_count": 1, "clean_count": 1}
    index = SimpleNamespace(collection_name="papers-baseline")
    test_set = [{"id": "sample"}]
    evaluation = SimpleNamespace(summary={"retrieval_hit_rate": 1.0})
    quality = {"passed": True}
    freshness = {"is_fresh": True}
    calls: list[str] = []

    monkeypatch.setattr(phase1, "load_settings", lambda: settings)
    monkeypatch.setattr(phase1, "load_raw_records", lambda path: calls.append("load_raw") or records)
    monkeypatch.setattr(
        phase1,
        "build_clean_dataframe",
        lambda source, run_date: calls.append("clean") or clean_df,
    )
    monkeypatch.setattr(phase1, "write_csv", lambda df, path: calls.append("write_csv"))
    monkeypatch.setattr(
        phase1,
        "write_json",
        lambda path, data: calls.append("write_manifest" if path == paths.baseline_manifest else "write_clean_json"),
    )
    monkeypatch.setattr(phase1, "sha256_file", lambda path: f"hash-{path.name}")
    monkeypatch.setattr(
        phase1.LocalEmbeddingIndex,
        "build",
        lambda df, settings, embeddings_output_path: calls.append("index") or index,
    )
    monkeypatch.setattr(phase1, "build_test_set", lambda df, path: calls.append("test_set") or test_set)
    monkeypatch.setattr(
        phase1,
        "evaluate_pipeline",
        lambda **kwargs: calls.append("evaluate") or evaluation,
    )
    monkeypatch.setattr(
        phase1,
        "run_data_quality_checks",
        lambda df, settings, report_name: calls.append("quality") or quality,
    )
    monkeypatch.setattr(
        phase1,
        "build_freshness_report",
        lambda df, settings, report_path: calls.append("freshness") or freshness,
    )
    monkeypatch.setattr(
        phase1,
        "generate_phase1_report",
        lambda **kwargs: calls.append("report"),
    )

    phase1.main()

    assert calls == [
        "load_raw",
        "clean",
        "write_csv",
        "write_clean_json",
        "index",
        "test_set",
        "evaluate",
        "quality",
        "freshness",
        "write_manifest",
        "report",
    ]
