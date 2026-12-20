import json
import os
import re
import urllib.request

from datetime import datetime, timezone


MAX_QUERIES = 4

SYSTEM = """
You are UNICRON's research planner.

Break the user's research objective into complementary
web search queries.

Requirements:
- Return only a JSON object with a queries array.
- Generate three concise, independent search queries.
- Preserve the user's original topic and constraints.
- Prefer primary and official sources where relevant.
- For current information, include the current year.
- Include different aspects of complex questions.
- Do not invent facts or answer the question.
- Do not include personal information unnecessarily.
- Each query must be suitable for a web search engine.
""".strip()


def normalize_queries(question, candidates):
    queries = [question.strip()[:500]]

    for item in candidates:
        if not isinstance(item, str):
            continue

        value = re.sub(r"\s+", " ", item).strip()[:300]

        if len(value) < 5:
            continue

        if value.casefold() not in {
            query.casefold() for query in queries
        }:
            queries.append(value)

        if len(queries) >= MAX_QUERIES:
            break

    return queries


def fallback_queries(question):
    year = datetime.now(timezone.utc).year

    candidates = [
        f"{question} official sources",
        f"{question} evidence research reports",
    ]

    if re.search(
        r"\b(latest|current|recent|today|now)\b",
        question,
        re.I,
    ):
        candidates.insert(0, f"{question} {year}")

    return normalize_queries(question, candidates)


def plan_research(question):
    base = os.getenv(
        "CIVITAS_LLM_BASE_URL",
        "http://127.0.0.1:42516/v1",
    ).rstrip("/")

    payload = {
        "model": os.getenv(
            "CIVITAS_LLM_MODEL",
            "unicron-qwen",
        ),
        "messages": [
            {
                "role": "system",
                "content": SYSTEM,
            },
            {
                "role": "user",
                "content": json.dumps({
                    "objective": question,
                    "current_date": datetime.now(
                        timezone.utc
                    ).date().isoformat(),
                }),
            },
        ],
        "temperature": 0,
        "max_tokens": 350,
        "chat_template_kwargs": {
            "enable_thinking": False,
        },
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "research_plan",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "queries": {
                            "type": "array",
                            "items": {
                                "type": "string"
                            },
                        },
                    },
                    "required": ["queries"],
                    "additionalProperties": False,
                },
            },
        },
    }

    try:
        request = urllib.request.Request(
            base + "/chat/completions",
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json"
            },
        )

        with urllib.request.urlopen(
            request, timeout=30
        ) as response:
            data = json.load(response)

        choice = data["choices"][0]

        if choice.get("finish_reason") != "stop":
            raise ValueError("Incomplete plan")

        plan = json.loads(
            choice["message"]["content"]
        )

        if not isinstance(plan["queries"], list):
            raise ValueError("Invalid query list")

        queries = normalize_queries(
            question, plan["queries"]
        )

        if len(queries) < 2:
            raise ValueError("Insufficient queries")

        return {
            "status": "planned",
            "method": "local_intelligence",
            "queries": queries,
        }

    except Exception as error:
        return {
            "status": "planned",
            "method": "deterministic_fallback",
            "queries": fallback_queries(question),
            "planner_error": type(error).__name__,
        }
