"""Conservative evidence deduplication and diversity ranking."""

import re
import unicodedata
from collections import Counter

from .research_quality import (
    rank_with_quality,
    source_host,
)

SIMILARITY_THRESHOLD = 0.85
HOST_PENALTY = 0.08

QUALIFIERS = {
    "not", "no", "never", "without",
    "may", "might", "could",
    "estimated", "approximately",
    "proposed", "pending", "confirmed",
    "unconfirmed", "preliminary",
    "increased", "decreased",
    "approved", "rejected",
    "before", "after", "unless",
}


def normalize(text):
    return " ".join(
        unicodedata.normalize(
            "NFKC", text
        ).casefold().split()
    )


def words(text):
    return re.findall(
        r"\b[\w-]+\b",
        normalize(text),
    )


def protected_signature(text):
    normalized = normalize(text)

    numbers = tuple(re.findall(
        r"[-+]?\d[\d,]*(?:\.\d+)?%?",
        normalized,
    ))

    qualifiers = tuple(
        word for word in words(text)
        if word in QUALIFIERS
    )

    currencies = tuple(re.findall(
        r"[$€£¥]|\b(?:usd|aed|eur|gbp)\b",
        normalized,
    ))

    return numbers, qualifiers, currencies


def shingles(text):
    tokens = words(text)

    if len(tokens) < 3:
        return set()

    return {
        tuple(tokens[i:i + 3])
        for i in range(len(tokens) - 2)
    }


def text_similarity(first, second):
    a = shingles(first)
    b = shingles(second)

    if not a or not b:
        return 0.0

    return len(a & b) / len(a | b)


def near_duplicate(first, second):
    if normalize(first) == normalize(second):
        return True

    if protected_signature(first) != protected_signature(second):
        return False

    return (
        text_similarity(first, second)
        >= SIMILARITY_THRESHOLD
    )


def deduplicate_passages(passages, question=""):
    ranked = rank_with_quality(passages, question=question)

    retained = []
    duplicates = []

    for candidate in ranked:
        match = next(
            (
                item for item in retained
                if near_duplicate(
                    candidate["text"],
                    item["text"],
                )
            ),
            None,
        )

        if match is None:
            retained.append({
                **candidate,
                "duplicate_sources": [],
            })
            continue

        duplicate = {
            "url": candidate.get("url"),
            "matched_url": match.get("url"),
            "similarity": round(
                text_similarity(
                    candidate["text"],
                    match["text"],
                ), 5
            ),
        }

        duplicates.append(duplicate)

        url = candidate.get("url")

        if (
            url
            and url != match.get("url")
            and url not in match["duplicate_sources"]
        ):
            match["duplicate_sources"].append(url)

    return retained, duplicates


def diversify_passages(passages):
    remaining = list(passages)
    selected = []
    host_counts = Counter()

    while remaining:
        def priority(item):
            host = source_host(
                item.get("url", "")
            )

            relevance = item["quality_score"]

            return relevance / (
                1 + HOST_PENALTY * host_counts[host]
            )

        best = max(
            range(len(remaining)),
            key=lambda i: priority(remaining[i]),
        )

        candidate = remaining.pop(best)

        host = source_host(
            candidate.get("url", "")
        )

        selected.append({
            **candidate,
            "diversity_score": round(
                priority(candidate), 5
            ),
        })

        host_counts[host] += 1

    return selected


def optimize_evidence(passages, question=""):
    unique, duplicates = deduplicate_passages(
        passages, question=question
    )

    ranked = diversify_passages(unique)

    return ranked, {
        "original_passages": len(passages),
        "unique_passages": len(unique),
        "duplicates_removed": len(duplicates),
        "duplicate_matches": duplicates,
        "distinct_hosts": len({
            source_host(item.get("url", ""))
            for item in ranked
            if source_host(item.get("url", ""))
        }),
        "source_independence_verified": False,
        "semantic_verification": False,
    }
