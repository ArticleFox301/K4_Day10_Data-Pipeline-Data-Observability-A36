from datetime import UTC, datetime

import pytest

from core.utils import first_sentence
from evaluation.testset import MAX_TEST_SAMPLES, MIN_DOCS, build_test_set
from ingestion.cleaning import build_clean_dataframe
from ingestion.crossref import PaperRecord


def _record(**overrides):
    values = {
        "paper_id": "10.1/example",
        "title": "A retrieval augmented paper",
        "summary": "A useful abstract about retrieval.",
        "authors": ["Ada Lovelace", "Alan Turing"],
        "categories": ["Artificial Intelligence", "RAG"],
        "primary_category": "Artificial Intelligence",
        "published": "2025-01-01",
        "updated": "2025-01-02T10:00:00Z",
        "abs_url": "https://doi.org/10.1/example",
        "pdf_url": "",
        "comment": "",
    }
    values.update(overrides)
    return PaperRecord(**values)


def _records(count: int = MIN_DOCS, **overrides):
    return [
        _record(paper_id="10.1/example" if i == 0 else f"10.1/{i}", title=f"Paper number {i}", **overrides)
        for i in range(count)
    ]


def _test_set(records):
    df = build_clean_dataframe(records, datetime(2025, 1, 11, tzinfo=UTC))
    return build_test_set(df, output_path=None)


def _sample_by_id(samples, sample_id: str):
    return next(sample for sample in samples if sample["id"] == sample_id)


def test_build_test_set_generates_expected_sample_types():
    samples = _test_set(_records())

    assert len(samples) == MIN_DOCS * 4
    assert {sample["question_type"] for sample in samples} == {
        "summary",
        "authors",
        "date",
        "categories",
    }
    for sample in samples:
        assert set(sample) == {
            "id",
            "question_type",
            "question",
            "ground_truth",
            "ground_truth_doc_ids",
        }
        assert len(sample["ground_truth_doc_ids"]) == 1
        assert sample["id"] == f"{sample['ground_truth_doc_ids'][0]}::{sample['question_type']}"
    assert len({sample["id"] for sample in samples}) == len(samples)


def test_ground_truth_matches_qa_extractor_output():
    samples = _test_set(_records())

    authors = _sample_by_id(samples, "10.1/example::authors")
    assert authors["ground_truth"] == "Ada Lovelace, Alan Turing"
    assert "who authored" in authors["question"].lower()

    date = _sample_by_id(samples, "10.1/example::date")
    assert date["ground_truth"] == "2025-01-01"
    assert "when was" in date["question"].lower()

    categories = _sample_by_id(samples, "10.1/example::categories")
    assert categories["ground_truth"] == "Artificial Intelligence, RAG"
    assert "what categories" in categories["question"].lower()

    summary = _sample_by_id(samples, "10.1/example::summary")
    assert summary["ground_truth"] == first_sentence("A useful abstract about retrieval.")


def test_build_test_set_skips_missing_fields():
    samples = _test_set(_records(authors=[], categories=[]))

    assert len(samples) == MIN_DOCS * 2
    assert {sample["question_type"] for sample in samples} == {"summary", "date"}


def test_build_test_set_uses_real_clean_paper_ids():
    samples = _test_set(_records())

    referenced = {doc_id for sample in samples for doc_id in sample["ground_truth_doc_ids"]}
    assert referenced == {f"10.1/{i}" for i in range(1, MIN_DOCS)} | {"10.1/example"}


def test_build_test_set_caps_large_corpus_at_24_balanced_samples():
    samples = _test_set(_records(count=10))

    assert len(samples) == MAX_TEST_SAMPLES
    counts = {
        question_type: sum(sample["question_type"] == question_type for sample in samples)
        for question_type in {sample["question_type"] for sample in samples}
    }
    assert counts == {"summary": 6, "authors": 6, "date": 6, "categories": 6}


def test_build_test_set_rejects_too_few_documents():
    df = build_clean_dataframe(_records(), datetime(2025, 1, 11, tzinfo=UTC))
    with pytest.raises(ValueError, match="Too few documents"):
        build_test_set(df.drop(df.index[: MIN_DOCS - 1]), output_path=None)


def test_build_test_set_round_trips_to_json(tmp_path):
    output_path = tmp_path / "test_set.json"
    samples = build_test_set(
        build_clean_dataframe(_records(), datetime(2025, 1, 11, tzinfo=UTC)),
        output_path=output_path,
    )

    assert output_path.exists()
    assert output_path.read_text(encoding="utf-8")  # non-empty JSON artifact
