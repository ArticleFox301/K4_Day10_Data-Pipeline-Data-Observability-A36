from pathlib import Path
from types import SimpleNamespace

import chromadb
import pandas as pd
import pytest

from core.config import load_settings
from retrieval import index as index_module
from retrieval.index import LocalEmbeddingIndex, _portable_path, _resolve_path


def _settings(top_k: int = 4):
    return SimpleNamespace(embedding_model="fake-model", top_k=top_k)


def _documents():
    return [
        {
            "record_id": "10.1/a::0",
            "paper_id": "10.1/a",
            "title": "Alpha paper",
            "content": "Title: Alpha paper\nSummary: about alpha.",
            "metadata": {
                "paper_id": "10.1/a",
                "title": "Alpha paper",
                "published": "2025-01-01",
                "authors_joined": "Ada Lovelace",
                "categories_joined": "AI",
                "summary": "about alpha.",
                "abs_url": "https://doi.org/10.1/a",
                "pdf_url": "",
            },
        },
        {
            "record_id": "10.1/b::1",
            "paper_id": "10.1/b",
            "title": "Beta paper",
            "content": "Title: Beta paper\nSummary: about beta.",
            "metadata": {
                "paper_id": "10.1/b",
                "title": "Beta paper",
                "published": "2025-02-01",
                "authors_joined": "Alan Turing",
                "categories_joined": "ML",
                "summary": "about beta.",
                "abs_url": "https://doi.org/10.1/b",
                "pdf_url": "",
            },
        },
    ]


def _make_index(tmp_path, name: str, documents, monkeypatch):
    monkeypatch.setattr(index_module, "MiniLMEmbeddings", lambda model_name: object())
    persist_path = tmp_path / "chroma"
    client = chromadb.PersistentClient(path=str(persist_path))
    client.create_collection(name=name)
    return LocalEmbeddingIndex(
        settings=_settings(),
        collection_name=name,
        documents=documents,
        persist_path=persist_path,
    )


def test_build_documents_maps_clean_schema():
    df = pd.DataFrame(
        [
            {
                "paper_id": "10.1/a",
                "title": "Alpha",
                "text_for_embedding": "Title: Alpha\nSummary: x",
                "published": "2025-01-01",
                "authors_joined": "Ada Lovelace",
                "categories_joined": "AI",
                "summary": "x",
                "abs_url": "https://doi.org/10.1/a",
                "pdf_url": "",
            }
        ]
    )

    documents = LocalEmbeddingIndex._build_documents(df)

    assert len(documents) == 1
    assert documents[0]["record_id"] == "10.1/a::0"
    assert documents[0]["paper_id"] == "10.1/a"
    assert documents[0]["content"] == "Title: Alpha\nSummary: x"
    assert documents[0]["metadata"]["published"] == "2025-01-01"
    assert set(documents[0]["metadata"]) == {
        "paper_id",
        "title",
        "published",
        "authors_joined",
        "categories_joined",
        "summary",
        "abs_url",
        "pdf_url",
    }


def test_derive_collection_name_maps_state_paths():
    settings = load_settings()

    assert (
        LocalEmbeddingIndex._derive_collection_name(settings, settings.paths.embeddings_json)
        == "papers-baseline"
    )
    assert (
        LocalEmbeddingIndex._derive_collection_name(settings, settings.paths.corrupted_embeddings_json)
        == "papers-corrupted"
    )
    assert (
        LocalEmbeddingIndex._derive_collection_name(settings, settings.paths.repaired_embeddings_json)
        == "papers-repaired"
    )
    assert LocalEmbeddingIndex._derive_collection_name(settings, None) == "papers-baseline"
    assert LocalEmbeddingIndex._derive_collection_name(settings, Path("some/other_thing.json")) == "other-thing"


def test_manifest_paths_are_portable(tmp_path):
    project = tmp_path / "proj"
    chroma_dir = project / "data" / "chroma"

    assert _portable_path(chroma_dir, project) == str(Path("data") / "chroma")
    assert _resolve_path(Path("data") / "chroma", project) == chroma_dir.resolve()

    outside = tmp_path / "outside"
    assert _portable_path(outside, project) == str(outside.resolve())
    assert _resolve_path(outside, project) == outside.resolve()


def test_build_writes_auditable_run_metadata(tmp_path, monkeypatch):
    import json

    from types import SimpleNamespace

    class FakeEmbeddings:
        def embed_query(self, text):
            return [1.0, 0.0, 0.0]

        def embed_documents(self, texts):
            return [[1.0, 0.0, 0.0]] * len(texts)

    monkeypatch.setattr(index_module, "MiniLMEmbeddings", lambda model_name: FakeEmbeddings())
    test_set_path = tmp_path / "test_set.json"
    test_set_path.write_text('[{"id": "sample"}]', encoding="utf-8")
    settings = SimpleNamespace(
        embedding_model="fake-model",
        top_k=4,
        model_name="gemini-2.5-flash",
        llm_provider="gemini",
        baseline_collection_name="papers-baseline",
        corrupted_collection_name="papers-corrupted",
        repaired_collection_name="papers-repaired",
        paths=SimpleNamespace(
            project_dir=tmp_path,
            chroma_dir=tmp_path / "chroma",
            embeddings_json=tmp_path / "embeddings.json",
            corrupted_embeddings_json=tmp_path / "embeddings_c.json",
            repaired_embeddings_json=tmp_path / "embeddings_r.json",
            eval_testset=test_set_path,
        ),
    )

    LocalEmbeddingIndex.build(_build_documents_df(), settings=settings)

    manifest = json.loads((tmp_path / "embeddings.json").read_text(encoding="utf-8"))
    assert manifest["persist_path"] == str(Path("chroma"))
    assert manifest["collection_name"] == "papers-baseline"
    assert manifest["top_k"] == 4
    assert manifest["llm_provider"] == "gemini"
    assert manifest["llm_model"] == "gemini-2.5-flash"
    assert manifest["test_set_sha256"]
    assert manifest["document_count"] == 1
    assert "run_at_utc" in manifest


def _build_documents_df():
    return pd.DataFrame(
        [
            {
                "paper_id": "10.1/a",
                "title": "Alpha",
                "text_for_embedding": "Title: Alpha\nSummary: x",
                "published": "2025-01-01",
                "authors_joined": "Ada Lovelace",
                "categories_joined": "AI",
                "summary": "x",
                "abs_url": "https://doi.org/10.1/a",
                "pdf_url": "",
            }
        ]
    )


def test_lookup_by_paper_id_and_title(tmp_path, monkeypatch):
    index = _make_index(tmp_path, "lookup-test", _documents(), monkeypatch)

    assert index.lookup("10.1/a")["paper_id"] == "10.1/a"
    assert index.lookup("ALPHA PAPER")["title"] == "Alpha paper"
    assert index.lookup("10.1/missing") is None


def test_search_returns_scored_results(tmp_path, monkeypatch):
    class FakeEmbeddings:
        def embed_query(self, text):
            return [1.0, 0.0, 0.0]

        def embed_documents(self, texts):
            return [[1.0, 0.0, 0.0]] * len(texts)

    monkeypatch.setattr(index_module, "MiniLMEmbeddings", lambda model_name: FakeEmbeddings())
    name = "search-test"
    persist_path = tmp_path / "chroma"
    client = chromadb.PersistentClient(path=str(persist_path))
    collection = client.create_collection(name=name, configuration={"hnsw": {"space": "cosine"}})
    documents = _documents()
    collection.add(
        ids=[document["record_id"] for document in documents],
        embeddings=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
        documents=[document["content"] for document in documents],
        metadatas=[document["metadata"] for document in documents],
    )

    index = LocalEmbeddingIndex(
        settings=_settings(top_k=2),
        collection_name=name,
        documents=documents,
        persist_path=persist_path,
    )

    results = index.search("alpha query")

    assert [result.paper_id for result in results] == ["10.1/a", "10.1/b"]
    assert results[0].score == pytest.approx(1.0)
    assert results[1].score == pytest.approx(0.0)
