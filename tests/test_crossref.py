from dataclasses import asdict
import json

import pytest

from ingestion.crossref import load_raw_records, parse_crossref_payload


def test_parse_crossref_payload_normalizes_and_deduplicates():
    item = {
        "DOI": "10.1234/Example",
        "title": ["  A <i>RAG</i> paper  "],
        "abstract": "<jats:p>An  abstract.</jats:p>",
        "author": [{"given": "Ada", "family": "Lovelace"}],
        "subject": ["Artificial Intelligence", "Artificial Intelligence"],
        "published-online": {"date-parts": [[2025, 2, 3]]},
        "indexed": {"date-time": "2025-02-04T10:00:00Z"},
        "URL": "https://doi.org/10.1234/example",
        "link": [{"URL": "https://example.test/paper.pdf", "content-type": "application/pdf"}],
        "container-title": ["Journal of Tests"],
    }

    records = parse_crossref_payload({"message": {"items": [item, item, {"title": ["No DOI"]}]}})

    assert len(records) == 1
    record = records[0]
    assert record.paper_id == "10.1234/example"
    assert record.title == "A RAG paper"
    assert record.summary == "An abstract."
    assert record.authors == ["Ada Lovelace"]
    assert record.categories == ["Artificial Intelligence"]
    assert record.published == "2025-02-03"
    assert record.updated == "2025-02-04T10:00:00Z"
    assert record.pdf_url.endswith("paper.pdf")


def test_parse_crossref_payload_rejects_invalid_shape():
    with pytest.raises(ValueError, match="message.items"):
        parse_crossref_payload({"message": {}})


def test_load_raw_records_round_trip(tmp_path):
    records = parse_crossref_payload(
        {"message": {"items": [{"DOI": "10.1/test", "title": ["Test paper"]}]}}
    )
    path = tmp_path / "records.json"
    path.write_text(json.dumps([asdict(records[0])]), encoding="utf-8")

    assert load_raw_records(path) == records
