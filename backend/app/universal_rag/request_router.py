import re

from .capabilities import describe_capabilities
from .conversation import converse


def classify_request(question, mode="auto", document_ids=None):
    text = re.sub(
        r"\s+", " ", question.casefold()
    ).strip()

    if mode in ("cloud", "research", "deep_research"):
        return mode

    if mode == "knowledge":
        return "knowledge"

    if text.startswith("general:"):
        return "conversation"

    capability_patterns = (
        r"^(?:please\s+)?(?:explain|describe|tell me about|"
        r"what are|what is|how does)\s+"
        r"(?:your|unicron'?s)\s+"
        r"(?:conversation\s+)?memory"
        r"(?:\s+(?:capabilities|limitations|system|work|works|and|features))*[?.! ]*$",

        r"^(?:do you have|do you support)\s+"
        r"(?:persistent|conversation|long-term)\s+memory[?.! ]*$",

        r"\bwhat\s+(?:capabilities|features|abilities|"
        r"limitations|functions)\s+do\s+you\s+have\b",

        r"\b(?:describe|explain|list|show|tell me about)"
        r"\s+(?:me\s+)?(?:your|unicron'?s)\s+"
        r"(?:capabilities|features|abilities|limitations|functions)\b",

        r"\bwhat\s+(?:are|is)\s+(?:your|unicron'?s)\s+"
        r"(?:capabilities|features|abilities|limitations|functions)\b",

        r"\b(?:your|unicron'?s)\s+"
        r"(?:capabilities|features|limitations|abilities)\b",

        r"\bwhat\s+can\s+you\s+"
        r"(?:do|perform|handle|help with)\b",

        r"\bwhat\s+are\s+you\s+capable\s+of\b",

        r"\bwho\s+are\s+you\b",
    )

    document_reference = re.search(
        r"\b(?:according to|document|report|pdf|file|dataset)\b",
        text,
    )

    if not document_reference and any(
        re.search(pattern, text)
        for pattern in capability_patterns
    ):
        return "capabilities"

    if re.fullmatch(
        r"(?:hi|hello|hey|good morning|good evening|"
        r"how are you|thank you|thanks)[!?. ]*",
        text,
    ):
        return "conversation"

    if mode in ("general", "local"):
        return "conversation"

    # Explicit document scopes, including empty scopes,
    # must never fall through to automatic general routing.
    if mode == "auto" and document_ids is not None:
        return "knowledge"

    # Automatic mode remains private by default. Explicit research intent only
    # suggests the consent-gated mode; it never initiates external calls.
    if not document_ids and re.search(r"^(?:please )?(?:deep research|research|search (?:the )?web|look up online|browse the web)\b", text):
        return "research_selection"
    if document_ids or document_reference:
        return "knowledge"
    if re.search(r"^(?:please )?(?:explain|define|teach me about|how does|how do|write|draft|translate|brainstorm)\b", text):
        return "conversation"
    if re.search(r"^(?:what (?:is|are) (?:the )?(?:capital|meaning|definition) of|what is machine learning|what is artificial intelligence)\b", text):
        return "conversation"
    return "knowledge"


def route_request(engine, question, history=None, mode="auto", document_ids=None):
    intent = classify_request(question, mode, document_ids)

    if intent == "research_selection":
        return {"answer": "Select Web Research or Deep Research, then authorize external processing. Nothing has been sent online.", "sources": [], "status": "external_consent_required", "method": "system_capabilities"}

    if intent == "capabilities":
        return describe_capabilities(engine)

    if intent == "conversation":
        if question.casefold().startswith("general:"):
            question = question.split(":", 1)[1].strip()

        return converse(question, history)

    return None


def general_history_pairs(history):
    result = []

    for index in range(1, len(history)):
        assistant = history[index]
        user = history[index - 1]

        if (
            assistant.get("role") == "assistant"
            and user.get("role") == "user"
            and assistant.get("metadata", {}).get("method")
                == "general_conversation"
            and assistant.get("metadata", {}).get("status")
                == "generated"
        ):
            result.extend([user, assistant])

    return result[-64:]


def knowledge_history_pairs(history, document_ids):
    result = []

    for index in range(1, len(history)):
        assistant = history[index]
        user = history[index - 1]
        metadata = assistant.get("metadata", {})

        if (
            assistant.get("role") == "assistant"
            and user.get("role") == "user"
            and metadata.get("method") not in (
                "general_conversation",
                "system_capabilities",
                "cloud_intelligence",
                "google_grounded_research",
                "web_research",
                "deep_research",
            )
            and metadata.get("intent") not in (
                "cloud", "research", "deep_research"
            )
            and "document_ids" in metadata
            and (
                (metadata["document_ids"] is None
                 and document_ids is None)
                or (
                    metadata["document_ids"] is not None
                    and document_ids is not None
                    and sorted(metadata["document_ids"])
                        == sorted(document_ids)
                )
            )
        ):
            result.append(user)

    return result[-32:]
