import logging
import re

from fastapi import APIRouter, HTTPException

from .engine import DATA
from .analytics import analyze_dataset

router = APIRouter(prefix="/api/rag/analytics")


@router.get("/{digest}")
def analyze_document(digest: str):
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise HTTPException(400, "Invalid document ID")

    candidates = list(
        (DATA / "originals").glob(f"{digest}.*")
    )

    if not candidates:
        raise HTTPException(404, "Document not found")

    path = candidates[0]

    if path.suffix.lower() not in {
        ".csv", ".xlsx", ".json"
    }:
        raise HTTPException(
            422,
            "Analytics requires CSV, XLSX or JSON"
        )

    try:
        result = analyze_dataset(path)
        result["sha256"] = digest
        return result

    except Exception as exc:
        raise HTTPException(
            422, "Dataset analysis failed"
        ) from exc


from .analytics_intelligence import interpret_statistics


@router.post("/{digest}/interpret")
def interpret_document(digest: str):
    result = analyze_document(digest)

    try:
        interpretation = interpret_statistics(result)
        interpretation["sha256"] = digest

        return interpretation

    except Exception as exc:
        logging.getLogger(__name__).error(
            "Analytical interpretation failed: %s",
            type(exc).__name__,
        )
        raise HTTPException(
            503,
            "Analytical interpretation unavailable"
        ) from exc


from .analytics_report import build_report


@router.get("/{digest}/report")
def statistical_report(digest: str):
    result = analyze_document(digest)

    return {
        "sha256": digest,
        "report": build_report(result),
        "method": "deterministic",
        "status": "generated",
    }
