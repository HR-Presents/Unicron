import re
import math
from pathlib import Path

from .engine import DATA, COLLECTION
from .analytics import analyze_dataset
from qdrant_client import models


SUPPORTED = {".csv", ".xlsx", ".json"}


def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def number(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def route_dataset(engine, question, document_ids=None):
    # Never silently choose a dataset from a mixed library.
    if not document_ids or len(document_ids) != 1:
        return None

    digest = document_ids[0]

    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        return None

    paths = [
        p for p in (DATA / "originals").glob(f"{digest}.*")
        if p.is_file() and p.suffix.lower() in SUPPORTED
    ]

    if len(paths) != 1:
        return None

    q = normalize(question)

    # Only explicitly supported, unfiltered operations.
    remaining = {
        "how much remains",
        "how much is remaining",
        "how much is left",
        "what remains",
        "what is the remaining amount",
        "what is the remaining budget",
        "what is the net profit",
        "what is the total profit",
        "what is the difference between revenue and expenses",
        "calculate net profit",
        "calculate revenue minus expenses",
    }

    expenditure = {
        "how much has been spent",
        "how much was spent",
        "how much did we spend",
        "what is the total expenditure",
        "what are the total expenses",
        "what is the total expense",
        "calculate total expenses",
        "total expenses",
    }

    revenue = {
        "what is the total revenue",
        "how much revenue was generated",
        "calculate total revenue",
        "total revenue",
    }

    known = q in remaining | expenditure | revenue

    # Generic numerical column aggregations.
    generic = re.fullmatch(
        r"(?:what is (?:the )?|calculate )?"
        r"(total|sum|average|mean|median|minimum|maximum)"
        r"(?: of)? (.+)",
        q,
    )

    if not known and not generic:
        return None

    points, _ = engine.client.scroll(
        collection_name=COLLECTION,
        scroll_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="sha256",
                    match=models.MatchValue(value=digest),
                )
            ]
        ),
        limit=1,
        with_payload=True,
        with_vectors=False,
    )

    if not points:
        return None

    filename = points[0].payload["document"]

    data = analyze_dataset(paths[0])
    numeric = data["numeric_analysis"]

    columns = {}

    for name in numeric:
        columns.setdefault(normalize(name), []).append(name)

    def find_column(aliases):
        matches = [
            name
            for alias in aliases
            for name in columns.get(alias, [])
        ]
        return matches[0] if len(matches) == 1 else None

    revenue_column = find_column([
        "revenue", "income", "sales"
    ])

    expense_column = find_column([
        "expenses", "expense", "expenditure",
        "spending", "costs", "cost"
    ])

    def statistic(column, operation):
        if column is None:
            return None

        stats = numeric[column]

        # Avoid silently treating missing values as zero.
        if stats["count"] != data["rows"]:
            return None

        value = stats.get(operation)

        if value is None or not math.isfinite(value):
            return None

        return value

    if q in remaining:
        income = statistic(revenue_column, "sum")
        expenses = statistic(expense_column, "sum")

        if income is None or expenses is None:
            return {
                "answer": (
                    "I cannot calculate a complete remaining "
                    "amount from the available numerical columns."
                ),
                "sources": [],
                "status": "insufficient_evidence",
                "method": "deterministic_dataset",
            }

        value = income - expenses

        answer = (
            f"**{number(value)}** remains if you mean "
            "total revenue minus total expenses. [S1]\n\n"
            f"- Total {revenue_column}: {number(income)} [S1]\n"
            f"- Total {expense_column}: {number(expenses)} [S1]\n"
            f"- Difference: {number(value)} [S1]\n\n"
            "Currency and units are not specified. "
            "This is not necessarily an available budget."
        )

        evidence = (
            f"Records analyzed: {data['rows']}\n"
            f"Total {revenue_column}: {number(income)}\n"
            f"Total {expense_column}: {number(expenses)}\n"
            f"Difference: {number(value)}"
        )

    else:
        if q in expenditure:
            column = expense_column
            operation = "sum"
        elif q in revenue:
            column = revenue_column
            operation = "sum"
        else:
            operation, requested = generic.groups()

            operation = {
                "total": "sum",
                "average": "mean",
            }.get(operation, operation)

            column = find_column([requested])

        value = statistic(column, operation)

        if value is None:
            return {
                "answer": (
                    "I cannot calculate this statistic reliably. "
                    "Specify a numerical column with complete values."
                ),
                "sources": [],
                "status": "insufficient_evidence",
                "method": "deterministic_dataset",
            }

        label = "Total" if operation == "sum" else operation.title()

        answer = (
            f"{label} {column}: **{number(value)}** [S1]\n\n"
            f"Calculated using all {data['rows']:,} records "
            "in the analyzed table. [S1]\n\n"
            "Currency and units are not specified."
        )

        evidence = (
            f"Records analyzed: {data['rows']}\n"
            f"Column: {column}\n"
            f"Operation: {operation}\n"
            f"Calculated value: {number(value)}"
        )

    return {
        "answer": answer,
        "sources": [{
            "citation": "S1",
            "document": filename,
            "sha256": digest,
            "location": (
                f"Calculated statistics — {data['rows']} records"
            ),
            "text": evidence,
        }],
        "status": "citations_resolved",
        "method": "deterministic_dataset",
        "records_analyzed": data["rows"],
    }
