from observability.reporting import generate_corruption_report, generate_phase1_report


def _quality(passed: bool):
    return {
        "dataset_rows": 24,
        "checks_passed": 10 if passed else 5,
        "checks_total": 10,
        "passed": passed,
        "checks": [
            {
                "name": "row_count",
                "dimension": "volume",
                "value": 24,
                "expectation": "> 0",
                "passed": True,
            },
            {
                "name": "stale_row_count",
                "dimension": "freshness",
                "value": 3,
                "expectation": "= 0",
                "passed": passed,
            },
        ],
    }


def _freshness(fresh: bool):
    return {
        "source_timestamp_column": "published",
        "generated_at_utc": "2026-08-06T09:00:00+00:00",
        "latest_source_timestamp": "2026-08-01T00:00:00+00:00",
        "oldest_source_timestamp": "2026-02-12T00:00:00+00:00",
        "freshness_threshold_days": 180,
        "stale_rows": 0 if fresh else 3,
        "invalid_timestamp_rows": 0,
        "total_rows": 24,
        "is_fresh": fresh,
    }


def test_generate_phase1_report_contains_evidence_sections(tmp_path):
    report_path = tmp_path / "phase1_report.md"
    source_summary = {
        "source": "Crossref REST API",
        "raw_record_count": 24,
        "clean_record_count": 24,
        "collection_name": "papers-baseline",
    }
    metrics = {
        "retrieval_hit_rate": 1.0,
        "mean_token_f1": 0.95,
        "judge_accuracy": 0.9,
        "mean_judge_score": 4.5,
    }

    generate_phase1_report(
        report_path=report_path,
        source_summary=source_summary,
        metrics=metrics,
        quality=_quality(passed=True),
        freshness=_freshness(fresh=True),
    )

    text = report_path.read_text(encoding="utf-8")
    assert "## Bằng chứng nguồn dữ liệu" in text
    assert "`raw_record_count`: 24" in text
    assert "## Kết quả RAG baseline" in text
    assert "`retrieval_hit_rate` | 1.0000" in text
    assert "## Chất lượng dữ liệu" in text
    assert "| row_count | volume |" in text
    assert "## Bằng chứng freshness" in text
    assert "Trạng thái: `FRESH`" in text


def test_generate_corruption_report_computes_delta_and_recovery(tmp_path):
    report_path = tmp_path / "corruption_report.md"
    baseline = {"retrieval_hit_rate": 1.0, "mean_token_f1": 1.0, "judge_accuracy": 1.0, "mean_judge_score": 5}
    corrupted = {"retrieval_hit_rate": 0.875, "mean_token_f1": 0.7674, "judge_accuracy": 0.7639, "mean_judge_score": 4.0556}
    repaired = {"retrieval_hit_rate": 1.0, "mean_token_f1": 1.0, "judge_accuracy": 1.0, "mean_judge_score": 5}

    generate_corruption_report(
        report_path=report_path,
        baseline_metrics=baseline,
        corrupted_metrics=corrupted,
        repaired_metrics=repaired,
        corrupted_quality=_quality(passed=False),
        repaired_quality=_quality(passed=True),
        corrupted_freshness=_freshness(fresh=False),
        repaired_freshness=_freshness(fresh=True),
    )

    text = report_path.read_text(encoding="utf-8")
    assert "## So sánh RAG metrics" in text
    assert "| `retrieval_hit_rate` | 1.0000 | 0.8750 | 1.0000 | -0.1250 | 0.1250 |" in text
    assert "## Tín hiệu dữ liệu quan sát được" in text
    assert "| Corrupted | 24 | 5/10 | 3 | 0 | không |" in text
    assert "| Repaired | 24 | 10/10 | 0 | 0 | có |" in text
    assert "## Kết luận dựa trên bằng chứng" in text
    assert "**-0.1250**" in text
