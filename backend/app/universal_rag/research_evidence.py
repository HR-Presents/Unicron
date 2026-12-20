import re
import time

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from .web_fetch import fetch_webpage
from .research_ranking import rank_passages
from .research_diversity import optimize_evidence
from .research_quality import provenance_summary
from .evidence_security import suspicious


MAX_PAGES = 6
DEEP_MAX_PAGES = 10
DEEP_MAX_PASSAGES = 24
DEEP_MAX_EVIDENCE_CHARS = 24000
MAX_PASSAGES = 12
PASSAGE_SIZE = 900
MAX_EVIDENCE_CHARS = 12000

STOP_WORDS = {
    "the", "and", "for", "with", "what",
    "which", "this", "that", "from", "are",
    "was", "were", "about", "please",
    "research", "find", "tell", "give",
}


def is_advertisement(url):
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower()
        path = parsed.path.lower()

        return (
            host == "doubleclick.net"
            or host.endswith(".doubleclick.net")
            or host == "googleadservices.com"
            or host.endswith(".googleadservices.com")
            or path.startswith((
                "/aclick",
                "/pagead/",
                "/go/v1/",
            ))
        )

    except ValueError:
        return True


def tokens(text):
    return {
        word for word in re.findall(
            r"\b[\w-]{3,}\b",
            text.casefold()
        )
        if word not in STOP_WORDS
    }


def relevance(question, text):
    query = tokens(question)
    words = tokens(text)

    if not query:
        return 0.0

    return len(query & words) / len(query)


def split_passages(text):
    text = text.strip()
    start = 0

    while start < len(text):
        end = min(
            start + PASSAGE_SIZE,
            len(text),
        )

        if end < len(text):
            boundary = text.rfind(
                " ", start + 600, end
            )

            if boundary > start:
                end = boundary

        passage = text[start:end].strip()

        if passage:
            yield passage

        if end >= len(text):
            break

        next_start = max(start + 1, end - 120)
        boundary = text.rfind(" ", start + 1, next_start)
        start = boundary + 1 if boundary > start else next_start


def read_source(source):
    url = source["url"]

    if is_advertisement(url):
        return None, "advertisement"

    result = fetch_webpage(url)

    if result["status"] != "fetched":
        return None, "fetch_failed"

    if is_advertisement(result["url"]):
        return None, "advertisement_redirect"

    text = result["text"]

    if suspicious(text) or suspicious(source["title"]):
        return None, "evidence_quarantined"

    return {
        **source,
        "url": result["url"],
        "text": text,
        "evidence_type": "webpage",
        "retrieved_at": result["retrieved_at"],
        "truncated": result["truncated"],
        "publication_date": result.get("publication_date"),
        "modified_date": result.get("modified_date"),
        "publication_date_conflict": result.get(
            "publication_date_conflict", False
        ),
        "chronology_conflict": result.get(
            "chronology_conflict", False
        ),
        "publication_date_verified": False,
    }, None


def collect_evidence(question, sources, deep=False):
    page_limit = DEEP_MAX_PAGES if deep else MAX_PAGES
    passage_limit = DEEP_MAX_PASSAGES if deep else MAX_PASSAGES
    character_limit = (
        DEEP_MAX_EVIDENCE_CHARS
        if deep else MAX_EVIDENCE_CHARS
    )
    started = time.perf_counter()

    candidates = [
        source for source in sources
        if not is_advertisement(source["url"])
    ]

    candidates.sort(
        key=lambda source: relevance(
            question,
            source["title"] + " " + source.get("text", ""),
        ),
        reverse=True,
    )

    candidates = candidates[:page_limit]

    pages = []
    failures = []
    seen = set()

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = pool.map(read_source, candidates)

        for source, (page, error) in zip(
            candidates, results
        ):
            if page:
                if page["url"] not in seen:
                    seen.add(page["url"])
                    pages.append(page)
            else:
                failures.append({
                    "url": source["url"],
                    "reason": error,
                })

    ranked = []

    for page in pages:
        for passage in split_passages(page["text"]):
            score = relevance(
                question,
                passage,
            )

            ranked.append({
                "title": page["title"],
                "url": page["url"],
                "text": passage,
                "score": round(score, 4),
                "type": "web",
                "evidence_type": "webpage",
                "retrieved_at": page["retrieved_at"],
                "publication_date": page.get("publication_date"),
                "modified_date": page.get("modified_date"),
                "publication_date_conflict": page.get(
                    "publication_date_conflict", False
                ),
                "chronology_conflict": page.get(
                    "chronology_conflict", False
                ),
                "publication_date_verified": False,
                "independently_verified": False,
            })

    ranking_method = "hybrid_bge_m3"

    try:
        ranked = rank_passages(question, ranked)
    except Exception:
        ranking_method = "lexical_fallback"

        ranked.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        ranked = [
            item for item in ranked
            if item["score"] > 0
        ]

    ranked, diversity_report = optimize_evidence(ranked, question=question)

    evidence = []
    total_chars = 0
    per_url = {}

    for passage in ranked:
        url = passage["url"]

        if per_url.get(url, 0) >= (3 if deep else 2):
            continue

        size = len(passage["text"])

        if total_chars + size > character_limit:
            continue

        evidence.append({
            **passage,
            "id": f"W{len(evidence) + 1}",
        })

        total_chars += size
        per_url[url] = per_url.get(url, 0) + 1

        if len(evidence) >= passage_limit:
            break

    return {
        "status": (
            "evidence_ready"
            if evidence else "insufficient_evidence"
        ),
        "sources": evidence,
        "pages_read": len(pages),
        "pages_attempted": len(candidates),
        "failures": failures,
        "evidence_characters": total_chars,
        "ranking_method": ranking_method,
        "quality_ranking_enabled": True,
        "diversity_ranking_enabled": True,
        "diversity": diversity_report,
        "provenance": provenance_summary(evidence),
        "elapsed_seconds": round(
            time.perf_counter() - started, 3
        ),
    }
