import re
import time

from .web_search import search_web


MAX_QUERIES = 3
MAX_SOURCES = 12


def query_variants(question):
    original = re.sub(
        r"\s+", " ", question
    ).strip()[:500]

    simplified = re.sub(
        r"\b(please|can you|could you|"
        r"tell me|find out|research|search for|"
        r"give me information about)\b",
        "",
        original,
        flags=re.I,
    )

    simplified = re.sub(
        r"\s+", " ", simplified
    ).strip(" ?.,")

    keywords = [
        word for word in simplified.split()
        if word.casefold() not in {
            "the", "a", "an", "of", "for",
            "in", "is", "are", "and", "about",
        }
    ]

    variants = [
        original,
        simplified,
        " ".join(keywords),
    ]

    return list(dict.fromkeys(
        value for value in variants
        if len(value) >= 3
    ))[:MAX_QUERIES]


def discover(question, limit=6):
    started = time.perf_counter()

    limit = max(1, min(limit, MAX_SOURCES))

    sources = []
    attempts = []
    seen = set()

    for query in query_variants(question):
        result = search_web(
            query,
            limit=limit,
            aggregate=False,
        )

        attempts.append({
            "query": query,
            "status": result["status"],
            "sources": len(result.get("sources", [])),
            "providers": result.get("attempts", []),
        })

        for source in result.get("sources", []):
            if source["url"] in seen:
                continue

            seen.add(source["url"])

            sources.append({
                **source,
                "id": f"W{len(sources) + 1}",
            })

            if len(sources) >= limit:
                break

        if len(sources) >= limit:
            break

    return {
        "status": (
            "discovery_completed"
            if sources else "discovery_failed"
        ),
        "sources": sources,
        "source_count": len(sources),
        "attempts": attempts,
        "elapsed_seconds": round(
            time.perf_counter() - started, 3
        ),
    }
