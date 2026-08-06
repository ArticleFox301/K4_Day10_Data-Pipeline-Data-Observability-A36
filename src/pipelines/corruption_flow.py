from __future__ import annotations

from datetime import UTC, datetime

import pandas as pd

from core.config import load_settings
from core.utils import project_relative, read_json, sha256_file, write_csv, write_json
from evaluation.metrics import evaluate_pipeline
from ingestion.cleaning import build_clean_dataframe
from ingestion.corruption import corrupt_clean_dataframe
from ingestion.crossref import load_raw_records
from observability.quality import build_freshness_report, run_data_quality_checks
from observability.reporting import generate_corruption_report
from retrieval.index import LocalEmbeddingIndex


def _require_artifacts(settings) -> None:
    required = {
        "baseline clean dataset": settings.paths.clean_json,
        "frozen evaluation set": settings.paths.eval_testset,
        "baseline metrics": settings.paths.baseline_metrics,
        "raw records snapshot": settings.paths.raw_records_json,
    }
    missing = [f"{name}: {path}" for name, path in required.items() if not path.exists()]
    if missing:
        raise FileNotFoundError(
            "Phase 2 requires a completed Phase 1. Missing artifacts:\n- " + "\n- ".join(missing)
        )


def _save_dataframe(df: pd.DataFrame, csv_path, json_path) -> None:
    write_csv(df, csv_path)
    write_json(json_path, df.to_dict(orient="records"))


def main() -> None:
    """Corrupt baseline data, measure impact, repair from raw, and compare."""
    settings = load_settings()
    _require_artifacts(settings)
    baseline_metrics = read_json(settings.paths.baseline_metrics)
    baseline_df = pd.DataFrame(read_json(settings.paths.clean_json))
    if baseline_df.empty:
        raise RuntimeError("Baseline clean dataset is empty; Phase 2 cannot run.")

    corrupted_df = corrupt_clean_dataframe(baseline_df, settings.paths.corruption_log)
    _save_dataframe(
        corrupted_df,
        settings.paths.corrupted_clean_csv,
        settings.paths.corrupted_clean_json,
    )
    corrupted_index = LocalEmbeddingIndex.build(
        corrupted_df,
        settings=settings,
        embeddings_output_path=settings.paths.corrupted_embeddings_json,
    )
    corrupted_evaluation = evaluate_pipeline(
        settings=settings,
        index=corrupted_index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.corrupted_metrics,
        answers_output_path=settings.paths.corrupted_answers,
    )
    corrupted_quality = run_data_quality_checks(
        corrupted_df, settings=settings, report_name="corrupted"
    )
    corrupted_freshness = build_freshness_report(
        corrupted_df,
        settings=settings,
        report_path=settings.paths.quality_dir / "corrupted_freshness_report.json",
    )

    # Repair from the immutable raw snapshot, never from corrupted rows or
    # baseline answers/metrics. This proves the pipeline can reconstruct data.
    raw_records = load_raw_records(settings.paths.raw_records_json)
    repaired_df = build_clean_dataframe(raw_records, datetime.now(UTC))
    if repaired_df.empty:
        raise RuntimeError("Repair produced an empty dataframe from the raw snapshot.")
    _save_dataframe(
        repaired_df,
        settings.paths.repaired_clean_csv,
        settings.paths.repaired_clean_json,
    )
    repaired_index = LocalEmbeddingIndex.build(
        repaired_df,
        settings=settings,
        embeddings_output_path=settings.paths.repaired_embeddings_json,
    )
    repaired_evaluation = evaluate_pipeline(
        settings=settings,
        index=repaired_index,
        test_set_path=settings.paths.eval_testset,
        metrics_output_path=settings.paths.repaired_metrics,
        answers_output_path=settings.paths.repaired_answers,
    )
    repaired_quality = run_data_quality_checks(
        repaired_df, settings=settings, report_name="repaired"
    )
    repaired_freshness = build_freshness_report(
        repaired_df,
        settings=settings,
        report_path=settings.paths.quality_dir / "repaired_freshness_report.json",
    )

    comparison_manifest = {
        "run_at_utc": datetime.now(UTC).isoformat(),
        "test_set_path": project_relative(settings.paths.eval_testset, settings.paths.project_dir),
        "test_set_sha256": sha256_file(settings.paths.eval_testset),
        "top_k": settings.top_k,
        "embedding_model": settings.embedding_model,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.model_name,
        "states": {
            "baseline": {"dataset_sha256": sha256_file(settings.paths.clean_json), "collection": settings.baseline_collection_name},
            "corrupted": {"dataset_sha256": sha256_file(settings.paths.corrupted_clean_json), "collection": settings.corrupted_collection_name},
            "repaired": {"dataset_sha256": sha256_file(settings.paths.repaired_clean_json), "collection": settings.repaired_collection_name},
        },
        "evaluators": {
            "baseline": baseline_metrics.get("evaluator", {}),
            "corrupted": corrupted_evaluation.summary.get("evaluator", {}),
            "repaired": repaired_evaluation.summary.get("evaluator", {}),
        },
    }
    write_json(settings.paths.comparison_manifest, comparison_manifest)

    generate_corruption_report(
        report_path=settings.paths.comparison_report,
        baseline_metrics=baseline_metrics,
        corrupted_metrics=corrupted_evaluation.summary,
        repaired_metrics=repaired_evaluation.summary,
        corrupted_quality=corrupted_quality,
        repaired_quality=repaired_quality,
        corrupted_freshness=corrupted_freshness,
        repaired_freshness=repaired_freshness,
        baseline_answers=read_json(settings.paths.baseline_answers),
        corrupted_answers=corrupted_evaluation.answers,
        repaired_answers=repaired_evaluation.answers,
        corruption_log=read_json(settings.paths.corruption_log),
        experiment_manifest=comparison_manifest,
    )
    print(
        "Phase 2 complete: "
        f"baseline_rows={len(baseline_df)}, corrupted_rows={len(corrupted_df)}, "
        f"repaired_rows={len(repaired_df)}"
    )
    print(
        "Retrieval hit rate: "
        f"baseline={baseline_metrics.get('retrieval_hit_rate')}, "
        f"corrupted={corrupted_evaluation.summary.get('retrieval_hit_rate')}, "
        f"repaired={repaired_evaluation.summary.get('retrieval_hit_rate')}"
    )
    print(f"Report: {settings.paths.comparison_report}")
