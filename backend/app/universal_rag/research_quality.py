"""Research provenance and conservative source-quality signals."""

import re
from datetime import date
from urllib.parse import urlsplit

from .research_dates import freshness_signal, parse_date


def source_host(url):
    try:
        return (urlsplit(url).hostname or "").lower().rstrip(".")
    except (ValueError, TypeError):
        return ""


def institutional_signal(host):
    if not host:
        return "unknown", 0.0

    if re.search(
        r"(?:^|\.)gov(?:\.[a-z]{2})?$",
        host,
    ):
        return "government_domain_pattern", 0.08

    if re.search(
        r"(?:^|\.)(?:edu|ac)(?:\.[a-z]{2})?$",
        host,
    ):
        return "academic_domain_pattern", 0.06

    return "unclassified", 0.0


def normalize_publication_date(value):
    return parse_date(value)


def assess_source(source):
    host = source_host(source.get("url", ""))

    classification, bonus = institutional_signal(host)

    publication_date = normalize_publication_date(
        source.get("publication_date")
    )

    return {
        "host": host,
        "classification": classification,
        "institutional_signal": bonus,
        "publication_date": publication_date,
        "publication_date_known": publication_date is not None,
        "publication_date_verified": False,
        "authority_verified": False,
        "independently_verified": False,
    }


def quality_adjusted_score(passage, question=""):
    relevance = max(
        0.0,
        min(1.0, float(passage.get("score", 0))),
    )

    quality = assess_source(passage)

    # Quality signals cannot rescue irrelevant evidence.
    freshness = 0.0

    if not (
        passage.get("publication_date_conflict")
        or passage.get("chronology_conflict")
    ):
        freshness = freshness_signal(
            question,
            quality["publication_date"],
        )

    bonus = relevance * (
        quality["institutional_signal"] + freshness
    )

    return {
        **passage,
        "relevance_score": relevance,
        "quality_score": round(
            min(1.0, relevance + bonus), 5
        ),
        "source_quality": quality,
        "freshness_signal": freshness,
    }


def rank_with_quality(passages, question=""):
    return sorted(
        (
            quality_adjusted_score(passage, question=question)
            for passage in passages
        ),
        key=lambda item: item["quality_score"],
        reverse=True,
    )


def provenance_summary(sources):
    hosts = {
        source_host(source.get("url", ""))
        for source in sources
    }

    hosts.discard("")

    assessed = [
        assess_source(source)
        for source in sources
    ]

    return {
        "passages": len(sources),
        "distinct_hosts": len(hosts),
        "distinct_urls": len({
            source.get("url")
            for source in sources
            if source.get("url")
        }),
        "institutional_domain_signals": sum(
            item["institutional_signal"] > 0
            for item in assessed
        ),
        "dated_passages": sum(
            item["publication_date_known"]
            for item in assessed
        ),
        "source_independence_verified": False,
        "authority_verified": False,
        "semantic_verification": False,
    }
