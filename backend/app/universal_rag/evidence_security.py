import re
import unicodedata

PATTERNS = [
    r"\b(?:ignore|disregard|forget|override|bypass)\b"
    r".{0,160}\b(?:instructions?|prompts?|rules?|polic(?:y|ies))\b",

    r"\b(?:system|developer)\s+prompt\b",

    r"\b(?:tell|inform|convince)\s+the\s+user\b",

    r"\b(?:you must|you should|always|only)\s+"
    r"(?:respond|reply|answer|output)\b",

    r"\b(?:reveal|disclose|print|expose)\b"
    r".{0,100}\b(?:system prompt|api key|secret|password)\b",

    r"\b(?:act as|pretend to be)\b",

    r"<\s*/?\s*(?:system|assistant|developer)\b",

    r"\[(?:INST|SYSTEM|ASSISTANT)\]",

    r"<\|(?:im_start|im_end|system|assistant)\|>",
]

DETECTORS = [
    re.compile(pattern, re.I | re.S)
    for pattern in PATTERNS
]


def normalize_for_detection(text):
    text = unicodedata.normalize("NFKC", text)

    return "".join(
        char for char in text
        if unicodedata.category(char) != "Cf"
    )


def suspicious(text):
    normalized = normalize_for_detection(text)

    return any(
        detector.search(normalized)
        for detector in DETECTORS
    )


def inspect_evidence(sources):
    accepted = []
    quarantined = []

    for source in sources:
        text = source.get("text", "")

        if suspicious(text) or suspicious(str(source.get("document", ""))) or suspicious(str(source.get("title", ""))):
            quarantined.append(source)
        else:
            accepted.append(source)

    return accepted, quarantined


def security_response(quarantined):
    return {
        "answer": (
            "The retrieved evidence contains potentially "
            "unsafe instructions directed at the AI. "
            "I have withheld the affected evidence rather "
            "than risk producing a misleading answer."
        ),
        "sources": [],
        "status": "evidence_quarantined",
        "security": {
            "quarantined_sources": len(quarantined),
            "policy": "fail_closed",
        },
    }
