from .analytics_report import build_report
from .analytics_indexed import analyze_indexed
from .context_budget import ContextBudgetError


def interpret_statistics(result):
    statistical_report = build_report(result)

    response = {
        "statistical_report": statistical_report,
        "statistical_report_method": "deterministic",
        "ai_interpretation_verified": False,
        "independently_verified": False,
        "method": "deterministic_statistics",
        "statistics": result,
        "coverage": {
            "numeric_columns_available": len(
                result["numeric_analysis"]
            ),
            "numeric_columns_included": 0,
        },
    }

    try:
        indexed = analyze_indexed(result)

        response.update({
            "interpretation": indexed["interpretation"],
            "findings": indexed["findings"],
            "context_budget": indexed["context_budget"],
            "statistical_values_preserved": True,
            "semantic_verification": False,
            "interpretation_method":
                "indexed_deterministic_statistics",
            "status": "generated",
            "coverage": indexed["context_budget"],
        })

    except (
        ContextBudgetError,
        ValueError,
        RuntimeError,
        OSError,
        KeyError,
        TypeError,
        IndexError,
    ) as error:

        response.update({
            "interpretation": (
                "AI-assisted statistical selection is unavailable. "
                "The deterministic statistical report remains available."
            ),
            "findings": [],
            "status": "withheld",
            "interpretation_method": "deterministic_fallback",
            "semantic_verification": False,
            "fallback_reason": type(error).__name__,
        })

    return response
