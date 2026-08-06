from __future__ import annotations

from datetime import UTC, datetime

from core.config import load_settings
from core.utils import write_json
from retrieval.agent import build_agent, run_agent_question
from retrieval.index import LocalEmbeddingIndex
from retrieval.qa import answer_question

DEMO_QUESTIONS = [
    "Summarize what JADE-Plus does for jawbone lesion diagnosis.",
    "Which paper proposes a multistage retrieval-augmented framework for oil and gas safety report generation and who authored it?",
    "List the papers in the corpus that evaluate a retrieval-augmented large language model for medical or clinical diagnosis.",
]


def main() -> None:
    settings = load_settings()
    if not settings.paths.embeddings_json.exists():
        raise FileNotFoundError(
            "Missing embedding manifest; run phase 1 before the agent demo. "
            f"Expected {settings.paths.embeddings_json}"
        )

    index = LocalEmbeddingIndex.load(settings, settings.paths.embeddings_json)
    agent = build_agent(settings, index)

    results = []
    for question in DEMO_QUESTIONS:
        lookup = answer_question(question, settings=settings, index=index)
        agent_answer = run_agent_question(agent, question)
        results.append(
            {
                "question": question,
                "agent_answer": agent_answer,
                "retrieved_doc_ids": lookup.retrieved_doc_ids,
                "retrieved_titles": lookup.retrieved_titles,
                "run_at_utc": datetime.now(UTC).isoformat(),
            }
        )

    write_json(settings.paths.demo_answers, results)
    print(f"Agent demo answers written to {settings.paths.demo_answers}")
    for result in results:
        print(f"\nQ: {result['question']}")
        print(f"A: {result['agent_answer'][:200]}")
        print(f"retrieved: {result['retrieved_doc_ids']}")


if __name__ == "__main__":
    main()
