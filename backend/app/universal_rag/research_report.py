"""Deterministic research reporting with traceable evidence."""

import json
import re

from .research_dates import parse_date
from .research_quality import source_host
from .research_structured import validate_selection

MAX_DISPLAYED_DISAGREEMENTS = 4


def safe_text(value):
    value = " ".join(str(value or "").split())

    return re.sub(
        r"([\\`*_{}\[\]<>|])",
        r"\\\1",
        value,
    )


def validate_quote(source_id, quote, sources):
    accepted, rejected = validate_selection(
        json.dumps({
            "findings": [{
                "source_id": source_id,
                "quote": quote,
            }]
        }),
        sources,
    )

    if len(accepted) != 1 or rejected:
        return None

    return accepted[0]


def build_research_report(
    findings,
    sources,
    coverage,
    assessment,
):
    lookup = {
        source["id"]: source
        for source in sources
    }

    lines = [
        "## Research findings",
        "",
    ]

    cited = set()
    accepted_findings = []

    for finding in findings:
        validated = validate_quote(
            finding["source_id"],
            finding["quote"],
            sources,
        )

        if not validated:
            continue

        source_id = validated["source_id"]
        quote = safe_text(validated["quote"])

        lines.append(f'- "{quote}" [{source_id}]')

        cited.add(source_id)
        accepted_findings.append(validated)

    if not accepted_findings:
        lines.append(
            "No model-selected quotations passed validation."
        )

    displayed = []

    for pair in assessment.get(
        "potential_disagreements", []
    ):
        first = validate_quote(
            pair.get("first_source"),
            pair.get("first_statement"),
            sources,
        )

        second = validate_quote(
            pair.get("second_source"),
            pair.get("second_statement"),
            sources,
        )

        if not first or not second:
            continue

        if first["source_id"] == second["source_id"]:
            continue

        displayed.append((first, second))

        if len(displayed) >= MAX_DISPLAYED_DISAGREEMENTS:
            break

    lines.extend([
        "",
        "## Cross-source assessment",
        "",
    ])

    if displayed:
        lines.append(
            "Potential differences were detected in "
            "the retrieved evidence. These require review."
        )

        for index, (first, second) in enumerate(
            displayed, 1
        ):
            lines.extend([
                "",
                f"**Potential disagreement {index}**",
            ])

            for finding in (first, second):
                source_id = finding["source_id"]
                quote = safe_text(finding["quote"])

                lines.append(
                    f'- "{quote}" [{source_id}]'
                )

                cited.add(source_id)

    else:
        lines.append(
            "No displayable potential disagreements "
            "were identified by the current comparison method."
        )

    lines.extend([
        "",
        "Absence of detected disagreement does not "
        "establish agreement or factual accuracy.",
        "",
        "## Source provenance",
        "",
    ])

    selected_sources = [
        source for source in sources
        if source["id"] in cited
    ]

    for source in selected_sources:
        source_id = source["id"]

        title = safe_text(
            source.get("title") or "Retrieved webpage"
        )

        host = safe_text(
            source_host(source.get("url", ""))
        )

        publication = parse_date(
            source.get("publication_date")
        )

        if source.get("publication_date_conflict"):
            publication = None

        publication_label = (
            publication or "Not established"
        )

        lines.extend([
            f"- [{source_id}] {title} ({host})",
            f"  - Publication: {publication_label}",
            "  - Publication metadata is not "
            "independently verified.",
        ])

    if not selected_sources:
        lines.append("No validated citations available.")

    lines.extend([
        "",
        "## Research coverage",
        "",
        f'- Sources discovered: '
        f'{coverage.get("sources_discovered", 0)}',
        f'- Webpages attempted: '
        f'{coverage.get("pages_attempted", 0)}',
        f'- Webpages read: '
        f'{coverage.get("pages_read", 0)}',
        f'- Retrieved passages: {len(sources)}',
        f'- Validated selected findings: '
        f'{len(accepted_findings)}',
        f'- Cited passages: {len(selected_sources)}',
        f'- Duplicate passages removed: '
        f'{coverage.get("diversity", {}).get("duplicates_removed", 0)}',
        f'- Potential disagreements detected: '
        f'{assessment.get("potential_disagreement_count", 0)}',
        f'- Potential disagreements displayed: '
        f'{len(displayed)}',
        f'- Statements omitted from comparison: '
        f'{assessment.get("statements_omitted", 0)}',
        "",
        "## Limitations",
        "",
        "- Quotations are validated against retrieved text.",
        "- Source claims are not independently verified facts.",
        "- Source authority and independence are not established.",
        "- Search and comparison coverage may be incomplete.",
        "- Semantic correctness has not been verified.",
    ])

    return {
        "answer": "\n".join(lines),
        "sources": selected_sources,
        "findings": accepted_findings,
        "displayed_disagreements": len(displayed),
        "quotation_integrity_validated": bool(cited),
        "semantic_verification": False,
        "report_method": "deterministic_evidence_report",
    }
