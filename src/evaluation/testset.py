from __future__ import annotations

from typing import Any

import pandas as pd

from core.utils import ensure_parent, first_sentence, write_json


MIN_DOCS = 5
MAX_TEST_SAMPLES = 24

_TITLE_QUESTION = "{verb} the paper '{title}'{suffix}"


def _summary_sample(paper_id: str, title: str, summary: str) -> dict[str, Any]:
    return {
        "id": f"{paper_id}::summary",
        "question_type": "summary",
        "question": f"Provide a one-sentence summary of the paper '{title}'.",
        "ground_truth": first_sentence(summary),
        "ground_truth_doc_ids": [paper_id],
    }


def _authors_sample(paper_id: str, title: str, authors_joined: str) -> dict[str, Any]:
    return {
        "id": f"{paper_id}::authors",
        "question_type": "authors",
        "question": f"Who authored the paper '{title}'? List the authors.",
        "ground_truth": authors_joined,
        "ground_truth_doc_ids": [paper_id],
    }


def _date_sample(paper_id: str, title: str, published: str) -> dict[str, Any]:
    return {
        "id": f"{paper_id}::date",
        "question_type": "date",
        "question": f"When was the paper '{title}' published? Give the publication date.",
        "ground_truth": published,
        "ground_truth_doc_ids": [paper_id],
    }


def _categories_sample(paper_id: str, title: str, categories_joined: str) -> dict[str, Any]:
    return {
        "id": f"{paper_id}::categories",
        "question_type": "categories",
        "question": f"What categories does the paper '{title}' belong to?",
        "ground_truth": categories_joined,
        "ground_truth_doc_ids": [paper_id],
    }


def build_test_set(df: pd.DataFrame, output_path) -> list[dict[str, Any]]:
    """Build an evaluation set from a cleaned dataframe.

    Every sample is generated from the stable ``paper_id`` of a cleaned
    record, so ``ground_truth_doc_ids`` always matches a real document and is
    never invented. Question phrasings are aligned with the extractors used in
    ``retrieval.qa`` (``who authored``/``list the authors``,
    ``when was``/``publication date``, ``what categories`` and a default
    summary request) so the expected answer is verifiable from paper content.
    Questions are generated in stable dataframe order and capped at 24 to
    keep three-state LLM evaluation affordable and reproducible. ``authors``,
    ``date`` and ``categories`` questions are only generated when the cleaned
    record actually carries that field.
    """
    if len(df) < MIN_DOCS:
        raise ValueError(
            f"Too few documents to build an evaluation set: got {len(df)}, need at least {MIN_DOCS}."
        )

    records = df.to_dict(orient="records")
    samples: list[dict[str, Any]] = []
    for row in records:
        paper_id = str(row["paper_id"]).strip()
        title = str(row["title"]).strip()
        if not paper_id or not title:
            continue

        summary = str(row["summary"]).strip()
        if not summary:
            continue
        samples.append(_summary_sample(paper_id, title, summary))

        authors_joined = str(row["authors_joined"]).strip()
        if authors_joined:
            samples.append(_authors_sample(paper_id, title, authors_joined))

        published = str(row["published"]).strip()
        if published:
            samples.append(_date_sample(paper_id, title, published))

        categories_joined = str(row["categories_joined"]).strip()
        if categories_joined:
            samples.append(_categories_sample(paper_id, title, categories_joined))

    if not samples:
        raise ValueError("No evaluation samples could be generated from the supplied dataframe.")

    samples = samples[:MAX_TEST_SAMPLES]

    if output_path is not None:
        ensure_parent(output_path)
        write_json(output_path, samples)
    return samples
