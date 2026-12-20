import re
from .grounding import cited_claims_supported


def normalize_citations(text):
    def expand(match):
        numbers = re.findall(
            r"W\s*(\d+)",
            match.group(0),
            flags=re.I,
        )

        return " ".join(
            f"[W{number}]" for number in numbers
        )

    return re.sub(
        r"\[\s*W\s*\d+"
        r"(?:\s*[,;]\s*W\s*\d+)*\s*\]",
        expand,
        text,
        flags=re.I,
    ).strip()


def citations_valid(text, sources):
    cited = set(re.findall(r"\[W(\d+)\]", text))

    allowed = {
        source["id"][1:] for source in sources
    }

    return (bool(cited) and cited.issubset(allowed)
            and cited_claims_supported(text, sources, "W"))


def extractive_report(sources):
    sections = [
        "## Retrieved research evidence",
        "",
        "A reliable synthesized answer could not be "
        "generated. The following are excerpts from "
        "the retrieved webpages, not verified conclusions.",
        "",
    ]

    for source in sources[:4]:
        text = source["text"][:700]

        text = re.sub(
            r"\[W\d+\]",
            "[source reference]",
            text,
        )

        text = re.sub(r"\s+", " ", text)

        text = re.sub(
            r"([\\`*_\[\]<>])",
            r"\\\1",
            text,
        )

        sections.append(
            f"- {text} [{source['id']}]"
        )

    return "\n\n".join(sections)
