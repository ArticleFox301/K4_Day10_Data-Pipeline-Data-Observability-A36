from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from core.config import load_settings
from core.utils import project_relative, read_json, sha256_file, write_csv, write_json
from evaluation.metrics import evaluate_pipeline
from evaluation.testset import build_test_set
from ingestion.cleaning import build_clean_dataframe
from ingestion.crossref import fetch_source_records, load_raw_records
from observability.quality import build_freshness_report, run_data_quality_checks
from observability.reporting import generate_phase1_report
from retrieval.index import LocalEmbeddingIndex


def _load_or_fetch_records(settings):
    """Use the frozen raw snapshot unless a refresh is explicitly requested."""
    if settings.refresh_source or not settings.paths.raw_records_json.exists():
        return fetch_source_records(settings), "fetched"
    return load_raw_records(settings.paths.raw_records_json), "snapshot"


def _prepare_test_set(df, settings) -> list[dict[str, Any]]:
    """Create the test set when absent/refreshing, otherwise validate the frozen set."""
    path = settings.paths.eval_testset
    if settings.refresh_test_set or not path.exists():
        return build_test_set(df, path)

    samples = read_json(path)
    if not isinstance(samples, list) or not samples:
        raise ValueError(f"Invalid evaluation set {path}: expected a non-empty JSON list.")

    clean_ids = set(df["paper_id"].astype(str))
    required = {"id", "question_type", "question", "ground_truth", "ground_truth_doc_ids"}
    for index, sample in enumerate(samples):
        if not isinstance(sample, dict) or not required.issubset(sample):
            raise ValueError(f"Invalid evaluation sample at index {index} in {path}.")
        doc_ids = sample["ground_truth_doc_ids"]
        if not isinstance(doc_ids, list) or not doc_ids or not set(map(str, doc_ids)).issubset(clean_ids):
            raise ValueError(
                f"Evaluation sample {sample.get('id', index)!r} references IDs outside the clean dataset. "
                "Set REFRESH_TEST_SET=1 to rebuild it from the current snapshot."
            )
    return samples


def main() -> None:
    """Run the reproducible baseline pipeline and persist every Phase 1 artifact."""
    settings = load_settings()
    run_date = datetime.now(UTC)

    records, source_mode = _load_or_fetch_records(settings)
    if not records:
        raise RuntimeError("No Crossref records are available for the baseline pipeline.")

    clean_df = build_clean_dataframe(records, run_date)
    if clean_df.empty:
        raise RuntimeError("Cleaning removed every source record; baseline index cannot be built.")

    cleaning_stats = dict(clean_df.attrs.get("cleaning_stats", {}))
    write_csv(clean_df, settings.paths.clean_csv)
    write_json(settings.paths.clean_json, clean_df.to_dict(orient="records"))

    index = LocalEmbeddingIndex.build(
        clean_df,
        settings=settings,
        embeddings_output_path=settings.paths.embeddings_json,
    )
    test_set = _prepare_test_set(clean_df, settings)

    evaluation = evaluate_pipeline(
        settings=settings,
        index=index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.baseline_metrics,
        answers_output_path=settings.paths.baseline_answers,
    )
    quality = run_data_quality_checks(clean_df, settings=settings, report_name="baseline")
    freshness = build_freshness_report(
        clean_df,
        settings=settings,
        report_path=settings.paths.freshness_report,
    )

    source_summary = {
        "source": settings.source_api,
        "source_mode": source_mode,
        "query": settings.source_query,
        "filter": settings.source_filter,
        "raw_api_response": project_relative(settings.paths.raw_api_response, settings.paths.project_dir),
        "raw_records": project_relative(settings.paths.raw_records_json, settings.paths.project_dir),
        "raw_record_count": len(records),
        "clean_record_count": len(clean_df),
        "evaluation_sample_count": len(test_set),
        "embedding_model": settings.embedding_model,
        "collection_name": index.collection_name,
        "run_at_utc": run_date.isoformat(),
        **cleaning_stats,
    }
    manifest = {
        "state": "baseline",
        "run_at_utc": run_date.isoformat(),
        "dataset_path": project_relative(settings.paths.clean_json, settings.paths.project_dir),
        "dataset_sha256": sha256_file(settings.paths.clean_json),
        "test_set_path": project_relative(settings.paths.eval_testset, settings.paths.project_dir),
        "test_set_sha256": sha256_file(settings.paths.eval_testset),
        "top_k": settings.top_k,
        "embedding_model": settings.embedding_model,
        "collection_name": index.collection_name,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.model_name,
        "evaluator": evaluation.summary.get("evaluator", {}),
    }
    write_json(settings.paths.baseline_manifest, manifest)
    source_summary["run_manifest"] = project_relative(settings.paths.baseline_manifest, settings.paths.project_dir)
    source_summary["test_set_sha256"] = manifest["test_set_sha256"]
    generate_phase1_report(
        report_path=settings.paths.baseline_report,
        source_summary=source_summary,
        metrics=evaluation.summary,
        quality=quality,
        freshness=freshness,
    )

    print(
        "Phase 1 complete: "
        f"raw={len(records)}, clean={len(clean_df)}, evaluation_samples={len(test_set)}, "
        f"quality={'PASS' if quality.get('passed') else 'FAIL'}, "
        f"freshness={'FRESH' if freshness.get('is_fresh') else 'STALE_OR_UNKNOWN'}"
    )
    print(f"Report: {settings.paths.baseline_report}")
