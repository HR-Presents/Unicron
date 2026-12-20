from .cloud import generate_cloud, cloud_status
from .research import research


EXTERNAL_MODES = frozenset({
    "cloud",
    "research",
    "deep_research",
})


def external_status():
    return {
        "cloud": cloud_status(),
        "research": {
            "registered": True,
            "live_availability_verified": False,
            "providers": ["local", "gemini"],
        },
        "deep_research": {
            "registered": True,
            "live_availability_verified": False,
            "maximum_queries": 4,
        },
        "external_consent_required": True,
        "automatic_private_document_sharing": False,
    }


def execute_external(
    question,
    mode,
    provider="local",
    consent=False,
):
    if mode not in EXTERNAL_MODES:
        raise ValueError("Invalid external intelligence mode")

    if not consent:
        raise PermissionError(
            "External intelligence requires explicit consent"
        )

    if provider not in ("local", "gemini"):
        raise ValueError("Invalid research provider")

    if mode == "cloud":
        result = generate_cloud(
            question,
            search=False,
        )

    else:
        result = research(
            question,
            provider=provider,
            deep=mode == "deep_research",
        )

    return {
        **result,
        "intent": mode,
        "mode": mode,
        "resolved_question": question,
        "document_ids": None,
        "private_library_accessed": False,
        "conversation_history_sent": False,
        "external_processing_requested": True,
        "external_consent": True,
    }
