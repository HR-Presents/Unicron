import os
import re
import time

from datetime import datetime, timezone
from urllib.parse import (
    urlsplit, urlunsplit, parse_qsl, urlencode
)

from ddgs import DDGS


MAX_RESULTS = 12
MAX_QUERY_LENGTH = 500


def configured_providers():
    value = os.getenv(
        "UNICRON_SEARCH_PROVIDERS",
        "google,yandex"
    )

    return list(dict.fromkeys(
        item.strip()
        for item in value.split(",")
        if item.strip()
    ))[:4]


def normalize_url(value):
    try:
        parsed = urlsplit(value)

        if parsed.scheme not in ("http", "https"):
            return None

        if not parsed.hostname:
            return None

        if parsed.username or parsed.password:
            return None

        if parsed.port not in (None, 80, 443):
            return None

        params = [
            (key, value)
            for key, value in parse_qsl(
                parsed.query,
                keep_blank_values=True,
            )
            if not key.lower().startswith("utm_")
            and key.lower() not in (
                "fbclid", "gclid", "msclkid"
            )
        ]

        return urlunsplit((
            parsed.scheme,
            parsed.netloc.lower(),
            parsed.path or "/",
            urlencode(params),
            "",
        ))

    except (ValueError, TypeError):
        return None


def clean_text(value, limit):
    return re.sub(
        r"\s+", " ", str(value or "")
    ).strip()[:limit]


def search_web(query, limit=8, aggregate=False):
    started = time.perf_counter()

    query = clean_text(query, MAX_QUERY_LENGTH)
    limit = max(1, min(int(limit), MAX_RESULTS))

    if len(query) < 3:
        return {
            "status": "invalid_query",
            "sources": [],
        }

    sources = []
    seen = set()
    attempts = []

    for provider in configured_providers():
        attempt_start = time.perf_counter()

        try:
            raw = DDGS(timeout=10).text(
                query,
                backend=provider,
                max_results=limit,
            )

        except Exception as error:
            attempts.append({
                "provider": provider,
                "status": "failed",
                "error_type": type(error).__name__,
                "seconds": round(
                    time.perf_counter() - attempt_start, 3
                ),
            })
            continue

        added = 0

        for item in raw:
            url = normalize_url(item.get("href", ""))

            if not url or url in seen:
                continue

            title = clean_text(item.get("title"), 300)
            snippet = clean_text(item.get("body"), 2000)

            if not title:
                continue

            seen.add(url)
            added += 1

            sources.append({
                "id": f"W{len(sources) + 1}",
                "title": title,
                "url": url,
                "domain": urlsplit(url).hostname,
                "text": snippet,
                "type": "web",
                "provider": provider,
                "evidence_type": ("search_snippet" if snippet else "discovery_only"),
                "independently_verified": False,
            })

            if len(sources) >= MAX_RESULTS:
                break

        attempts.append({
            "provider": provider,
            "status": "completed",
            "raw_results": len(raw),
            "accepted_results": added,
            "seconds": round(
                time.perf_counter() - attempt_start, 3
            ),
        })

        if not aggregate and len(sources) >= limit:
            break

        if len(sources) >= MAX_RESULTS:
            break

    sources = sources[:limit]

    return {
        "status": (
            "search_completed"
            if sources else "no_results"
        ),
        "query": query,
        "provider": "multi_provider",
        "sources": sources,
        "source_count": len(sources),
        "attempts": attempts,
        "retrieved_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "elapsed_seconds": round(
            time.perf_counter() - started, 3
        ),
    }
