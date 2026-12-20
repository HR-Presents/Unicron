"""Shared context allocation for private RAG."""

import json
import os

from .context_budget import (
    create_budget,
    fit_items,
    ContextBudgetError,
)

OUTPUT_TOKENS = 2048

RETRIEVAL_CANDIDATES = int(
    os.getenv("UNICRON_RAG_CANDIDATES", "24")
)

RETRIEVAL_CANDIDATES = max(
    5, min(RETRIEVAL_CANDIDATES, 64)
)


def render_messages(system, question, sources):
    evidence = "\n\n".join(
        f"[S{i}] {source['document']} | "
        f"{source['location']}\n{source['text']}"
        for i, source in enumerate(sources, 1)
    )

    return [
        {
            "role": "system",
            "content": system,
        },
        {
            "role": "user",
            "content": json.dumps({
                "evidence": evidence,
                "question": question,
            }, ensure_ascii=False),
        },
    ]


def prepare_rag_context(system, question, sources):
    budget = create_budget(
        output_tokens=OUTPUT_TOKENS
    )

    def render(selected):
        return render_messages(
            system, question, selected
        )

    selected, report = fit_items(
        list(sources),
        render,
        budget,
    )

    if not selected:
        raise ContextBudgetError(
            "No complete evidence fits the context"
        )

    return selected, render(selected), report


def context_failure():
    return {
        "answer": (
            "The available evidence could not be "
            "allocated safely within the local "
            "model context."
        ),
        "sources": [],
        "status": "context_unavailable",
        "verified": False,
    }
