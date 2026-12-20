from importlib.util import find_spec

REGISTRY = (
    (
        "cloud",
        "Cloud intelligence",
        "Use Google Gemini with explicit external consent.",
    ),
    (
        "research",
        "Web research",
        "Discover, read and analyze accessible webpages.",
    ),
    (
        "deep_discovery",
        "Deep research",
        "Plan and investigate multiple related search queries.",
    ),
    (
        "research_ranking",
        "Semantic evidence ranking",
        "Rank web evidence using local semantic embeddings.",
    ),
    (
        "engine",
        "Private knowledge retrieval",
        "Search uploaded documents and retrieve relevant evidence.",
    ),
    (
        "document_intelligence",
        "Document intelligence",
        "Summarize, review and compare selected documents.",
    ),
    (
        "analytics",
        "Data analytics",
        "Calculate statistics, totals, distributions and correlations.",
    ),
    (
        "synthesis",
        "Analytical synthesis",
        "Generate evidence-linked interpretations.",
    ),
    (
        "memory",
        "Persistent conversations",
        (
            "Store conversation history in a persistent local database. "
            "Reopen previous conversations after application restarts. "
            "Use available messages from the current conversation "
            "for contextual recall, subject to model context limits. "
            "No unrestricted recall across separate conversations."
        ),
    ),
    (
        "voice",
        "Voice intelligence",
        "Convert speech to text and generate spoken responses.",
    ),
    (
        "streaming",
        "Streaming intelligence",
        "Deliver progressive knowledge responses.",
    ),
    (
        "evidence_security",
        "Evidence security",
        "Detect known suspicious instruction patterns in evidence.",
    ),
    (
        "conversation",
        "General conversation",
        "Provide local model-based conversational assistance.",
    ),
)


def registered_capabilities():
    return [
        {
            "module": module,
            "name": name,
            "description": description,
            "registered": find_spec(
                f"{__package__}.{module}"
            ) is not None,
        }
        for module, name, description in REGISTRY
    ]


def describe_capabilities(engine):
    status = engine.status()
    capabilities = registered_capabilities()

    lines = [
        "I am **UNICRON**, your hybrid local and cloud intelligence assistant.",
        "",
        "## What I can perform",
        "",
    ]

    for item in capabilities:
        if item["registered"]:
            lines.append(
                f"- **{item['name']}:** "
                f"{item['description']}"
            )

    formats = ", ".join(
        item.upper().lstrip(".")
        for item in status.get("supported_formats", [])
    )

    lines.extend([
        "",
        "## Current knowledge engine",
        "",
        f"- Supported formats: {formats}",
        f"- Indexed passages: {status.get('indexed_chunks', 0)}",
        f"- Embedding model: {status.get('embedding_model', 'Unknown')}",
        "",
        "## Limitations",
        "",
        "- General model answers are not document-verified.",
        "- Generated interpretations may contain errors.",
        "- External intelligence requires explicit permission.",
        "- Private library documents are not automatically sent externally.",
        "- Submitted online queries may contain sensitive information.",
        "- Web research depends on accessible sources and provider availability.",
        "- Research citations do not guarantee factual accuracy.",
        "- I do not have unrestricted computer control.",
        "- Scanned documents may require OCR.",
        "- Registered modules are not proof of live availability.",
    ])

    return {
        "answer": "\n".join(lines),
        "sources": [],
        "status": "generated",
        "method": "system_capabilities",
        "grounding": "runtime_registry",
        "capabilities": capabilities,
    }
