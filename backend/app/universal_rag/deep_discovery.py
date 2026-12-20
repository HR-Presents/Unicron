import time

from concurrent.futures import ThreadPoolExecutor

from .research_planner import plan_research
from .web_search import search_web
from .research_evidence import is_advertisement


MAX_QUERIES = 4
MAX_SOURCES = 16
RESULTS_PER_QUERY = 5


def deep_discover(question):
    started = time.perf_counter()

    plan = plan_research(question)
    queries = plan["queries"][:MAX_QUERIES]

    def execute(query):
        try:
            return search_web(
                query,
                limit=RESULTS_PER_QUERY,
                aggregate=False,
            )
        except Exception as error:
            return {
                "status": "search_failed",
                "sources": [],
                "error_type": type(error).__name__,
            }

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(execute, queries))

    sources = []
    seen = set()
    investigations = []

    for query, result in zip(queries, results):
        investigations.append({
            "query": query,
            "status": result["status"],
            "sources_found": len(
                result.get("sources", [])
            ),
        })

    # Round-robin selection prevents the first
    # investigation from consuming the entire budget.

    for position in range(RESULTS_PER_QUERY):
        for query, result in zip(queries, results):

            candidates = result.get("sources", [])

            if position >= len(candidates):
                continue

            source = candidates[position]
            url = source["url"]

            if url in seen or is_advertisement(url):
                continue

            seen.add(url)

            sources.append({
                **source,
                "id": f"W{len(sources) + 1}",
                "discovery_query": query,
            })

            if len(sources) >= MAX_SOURCES:
                break

        if len(sources) >= MAX_SOURCES:
            break

    return {
        "status": (
            "discovery_completed"
            if sources else "discovery_failed"
        ),
        "sources": sources,
        "source_count": len(sources),
        "research_plan": plan,
        "investigations": investigations,
        "elapsed_seconds": round(
            time.perf_counter() - started, 3
        ),
    }
