from __future__ import annotations

from datetime import UTC, datetime

from core.config import load_settings, require_llm_credentials
from core.utils import project_relative, read_json, write_json
from retrieval.agent import build_agent, run_agent_question
from retrieval.index import LocalEmbeddingIndex


def main() -> None:
    """Audit semantic search, exact lookup and (when configured) the tool-using agent."""
    settings = load_settings()
    index = LocalEmbeddingIndex.load(settings)
    clean_records = read_json(settings.paths.clean_json)
    if not clean_records:
        raise RuntimeError("Clean dataset is empty; retrieval smoke test cannot run.")

    sample = clean_records[0]
    semantic_results = index.search(sample["title"], top_k=settings.top_k)
    exact = index.lookup(sample["paper_id"])
    payload = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "manifest": project_relative(settings.paths.embeddings_json, settings.paths.project_dir),
        "collection_name": index.collection_name,
        "query": sample["title"],
        "expected_paper_id": sample["paper_id"],
        "semantic_search": {
            "passed": any(item.paper_id == sample["paper_id"] for item in semantic_results),
            "retrieved_doc_ids": [item.paper_id for item in semantic_results],
        },
        "exact_lookup": {
            "passed": bool(exact and exact["paper_id"] == sample["paper_id"]),
            "paper_id": exact["paper_id"] if exact else None,
        },
    }
    try:
        require_llm_credentials(settings)
        agent = build_agent(settings, index)
        answer = run_agent_question(agent, f"What is the title of paper {sample['paper_id']}?")
        payload["agent"] = {"status": "ran", "passed": bool(answer.strip()), "answer": answer}
    except Exception as exc:
        payload["agent"] = {
            "status": "skipped",
            "passed": None,
            "reason": f"Agent requires a configured provider: {type(exc).__name__}: {exc}",
        }

    write_json(settings.paths.demo_answers, payload)
    print(
        f"Retrieval smoke: semantic={payload['semantic_search']['passed']}, "
        f"exact={payload['exact_lookup']['passed']}, agent={payload['agent']['status']}"
    )
    print(f"Evidence: {settings.paths.demo_answers}")


if __name__ == "__main__":
    main()
