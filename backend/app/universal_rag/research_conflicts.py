"""Conservative cross-source evidence comparison."""

import re
import unicodedata

from itertools import combinations

from .research_quality import source_host
from .research_diversity import near_duplicate

MAX_STATEMENTS = 120
MAX_REPORTED_PAIRS = 40

NUMBER = re.compile(
    r"(?<!\w)[+-]?\d[\d,]*(?:\.\d+)?%?(?!\w)"
)

NEGATION = {
    "not", "never", "no", "without",
}

UNCERTAINTY = {
    "may", "might", "could", "estimated",
    "approximately", "preliminary",
    "unconfirmed", "proposed", "pending",
}

STATUS = {
    "approved", "rejected", "pending",
    "completed", "cancelled", "confirmed",
    "unconfirmed",
}


def normalize(text):
    return " ".join(
        unicodedata.normalize(
            "NFKC", text
        ).casefold().split()
    )


def word_set(text):
    return set(re.findall(
        r"\b[a-z][a-z-]*\b",
        normalize(text),
    ))


def signature(text):
    normalized = normalize(text)
    words = word_set(text)

    return {
        "numbers": tuple(
            value.replace(",", "")
            for value in NUMBER.findall(normalized)
        ),
        "negation": sorted(words & NEGATION),
        "uncertainty": sorted(words & UNCERTAINTY),
        "status": sorted(words & STATUS),
    }


def comparison_template(text):
    text = NUMBER.sub("<number>", normalize(text))

    ignored = NEGATION | UNCERTAINTY | STATUS

    tokens = re.findall(
        r"<number>|[\w-]+",
        text,
    )

    return tuple(
        token for token in tokens
        if token not in ignored
    )


def compare_statements(first, second):
    a = first["text"]
    b = second["text"]

    host_a = source_host(first.get("url", ""))
    host_b = source_host(second.get("url", ""))

    if not host_a or not host_b or host_a == host_b:
        return None

    sig_a = signature(a)
    sig_b = signature(b)

    if near_duplicate(a, b):
        relation = "repeated_information"
        differences = []

    else:
        template_a = comparison_template(a)
        template_b = comparison_template(b)

        # Require closely matching statement structure.
        # Do not infer contradictions from topic similarity.
        if (
            len(template_a) < 6
            or template_a != template_b
        ):
            return None

        differences = [
            key for key in sig_a
            if sig_a[key] != sig_b[key]
        ]

        if not differences:
            return None

        relation = "potential_disagreement"

    return {
        "relation": relation,
        "first_source": first.get("id"),
        "second_source": second.get("id"),
        "first_url": first.get("url"),
        "second_url": second.get("url"),
        "first_statement": a,
        "second_statement": b,
        "different_attributes": differences,
        "first_signature": sig_a,
        "second_signature": sig_b,
        "requires_review": (
            relation == "potential_disagreement"
        ),
        "source_independence_verified": False,
        "contradiction_verified": False,
    }


def extract_statements(sources):
    statements = []

    for source in sources:
        sentences = re.split(
            r"(?<=[.!?])\s+(?=[A-Z0-9])|\n+",
            source.get("text", ""),
        )

        for sentence in sentences:
            sentence = sentence.strip()

            if not 30 <= len(sentence) <= 650:
                continue

            statements.append({
                "id": source.get("id"),
                "url": source.get("url"),
                "text": sentence,
            })

    return statements


def assess_cross_sources(sources):
    all_statements = extract_statements(sources)

    statements = all_statements[:MAX_STATEMENTS]

    repeated = []
    disagreements = []

    comparisons = 0

    for first, second in combinations(statements, 2):
        comparisons += 1

        result = compare_statements(first, second)

        if not result:
            continue

        if result["relation"] == "repeated_information":
            repeated.append(result)

        else:
            disagreements.append(result)

    return {
        "statements_available": len(all_statements),
        "statements_examined": len(statements),
        "statements_omitted": (
            len(all_statements) - len(statements)
        ),
        "comparisons": comparisons,
        "repeated_information_count": len(repeated),
        "potential_disagreement_count": len(disagreements),
        "repeated_information": repeated[:MAX_REPORTED_PAIRS],
        "potential_disagreements": disagreements[
            :MAX_REPORTED_PAIRS
        ],
        "method": "conservative_statement_comparison",
        "source_independence_verified": False,
        "contradiction_verified": False,
        "semantic_verification": False,
        "absence_of_conflict_proven": False,
    }
