"""Conservative lexical evidence checks. NOT semantic entailment.
A failed check means 'cannot verify by this method', not 'false'.
"""
import re
import unicodedata

CITATION = re.compile(r"\[([SW]\d+)\]")
STOP = set("a an the is are was were be been being has have had of for to in on as by at with from and that this it its s".split())
# Do not remove negative, conditional, comparative or status words.
QUALIFIERS = set("not no never neither nor pending preliminary approximate approximately estimated proposed possible potentially may might could expected unconfirmed unverified alleged planned conditional draft unless incomplete".split())
TRAILER = re.compile(r",?\s+(?:as (?:stated|indicated|reported|shown|provided|documented|noted)(?: directly)?(?: in (?:the )?(?:provided )?(?:evidence|document|record|source|text)(?: provided)?)?|according to (?:the )?(?:provided )?(?:evidence|document|record|source)(?: provided)?)\s*[.!]?$", re.I)
PREFIX = re.compile(r"^(?:according to (?:the )?(?:provided )?(?:evidence|document|record|source)[,:]\s*|based on (?:the )?(?:provided )?(?:evidence|document)[,:]\s*)", re.I)

def tokens(text):
    text = unicodedata.normalize("NFKC", str(text)).casefold().replace("’", "'")
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)
    text = re.sub(r"(?<=\w)'s\b", "", text)
    return [w for w in re.findall(r"[-+]?\d+(?:\.\d+)?%?|[\w]+|[$€£¥₹]", text) if w not in STOP]

def evidence_units(text):
    # Split at independent statements, but keep the actual number and subject together.
    return [x.strip() for x in re.split(r"\n+|;\s*|(?<=[.!?])\s+(?=[A-Z0-9])", str(text)) if x.strip()]

def clean_claim(text):
    text = CITATION.sub("", str(text))
    text = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", text)
    text = text.replace("**", "").replace("`", "").strip(" \n")
    text = PREFIX.sub("", text)
    return TRAILER.sub("", text).strip(" ,.!")

def claim_supported(claim, evidence):
    """Accept close extractive matches only, checking qualifiers on the same unit."""
    claim = clean_claim(claim)
    if not claim:
        return False
    wanted = tokens(claim)
    if not wanted:
        return False
    for raw in evidence_units(evidence):
        actual = tokens(raw)
        if not actual or set(actual) & QUALIFIERS - set(wanted):
            continue
        # A contiguous matching sequence avoids mixing attributes from separate facts.
        width = len(wanted)
        if any(actual[i:i+width] == wanted for i in range(len(actual)-width+1)):
            return True
    return False

def cited_claims_supported(answer, sources, prefix):
    """Every non-heading claim must have citations and a close match in its own evidence."""
    lookup = {str(s.get("citation") or (s.get("id") if prefix == "W" else None) or f"{prefix}{i}"): str(s.get("text", ""))
              for i, s in enumerate(sources, 1)}
    count = 0
    # Accept one factual statement per bullet or sentence. Citations directly after a
    # sentence stay with that sentence. Multi-sentence paragraphs fail conservatively.
    for line in str(answer).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line == "---":
            continue
        ids = CITATION.findall(line)
        if not ids or any(i not in lookup for i in ids):
            return False
        plain = CITATION.sub("", line).strip()
        parts = evidence_units(plain)
        if not parts:
            return False
        for part in parts:
            if not any(claim_supported(part, lookup[i]) for i in ids):
                return False
            count += 1
    return count > 0

def safe_excerpt(text):
    text = re.sub(r"\[[SW]\d+\]", "[source reference]", str(text))
    text = " ".join(text.split())
    return re.sub(r"([\\`*_{}\[\]<>])", r"\\\1", text)

def extractive_fallback(sources, prefix="S", limit=4):
    selected = []
    lines = ["I could not establish a sufficiently supported synthesized answer.",
             "", "Relevant retrieved excerpts (not independently verified):", ""]
    for i, source in enumerate(sources[:limit], 1):
        citation = f"{prefix}{i}"
        selected.append({**source, "citation": citation})
        lines.append(f"- {safe_excerpt(source.get('text', '')[:700])} [{citation}]")
    return {"answer": "\n".join(lines), "sources": selected, "status": "evidence_only",
            "method": "document_rag", "semantic_verification": False,
            "verification_method": "conservative_lexical_fallback"}

def budget_calculation(question, sources, document_ids):
    """Bounded, deterministic difference for one explicitly selected text document.
    Refuse ambiguous numeric inputs or absent/mismatched currencies.
    """
    if not document_ids or len(document_ids) != 1:
        return None
    q = question.casefold()
    if not re.search(r"\b(?:remains|remaining|left|unspent)\b", q):
        return None
    if "budget" not in q and not re.fullmatch(r"\s*(?:how much (?:remains|is remaining|is left)|what remains)[?.! ]*", q):
        return None
    from decimal import Decimal, InvalidOperation
    candidates = []
    amount = r"([\d,]+(?:\.\d{1,2})?)\s*(AED|USD|EUR|GBP|INR|JPY|PKR|CAD|AUD|SAR)\b"
    for i, source in enumerate(sources, 1):
        if source.get("sha256") != document_ids[0] or str(source.get("document","")).lower().endswith((".csv",".xlsx",".json")):
            continue
        text = source.get("text","")
        budgets = re.findall(r"\bbudget(?:\s+(?:is|of))?\s*:\s*"+amount+r"|\bbudget\s+(?:is|of)\s+"+amount, text, re.I)
        costs = re.findall(r"\b(?:actual expenditure|actual spending|actual expenses)(?:\s+(?:is|of))?\s*:\s*"+amount+r"|\b(?:actual expenditure|actual spending|actual expenses)\s+(?:is|of)\s+"+amount, text, re.I)
        if len(budgets)!=1 or len(costs)!=1:
            continue
        b = budgets[0][:2] if budgets[0][0] else budgets[0][2:]
        c = costs[0][:2] if costs[0][0] else costs[0][2:]
        if b[1].upper()!=c[1].upper() or set(tokens(text)) & QUALIFIERS:
            continue
        try:
            budget,spent=Decimal(b[0].replace(",","")),Decimal(c[0].replace(",",""))
        except InvalidOperation:
            continue
        if max(budget,spent)>Decimal("9007199254740991"):
            continue
        candidates.append((i,source,budget,spent,b[1].upper()))
    if len(candidates)!=1:
        return None
    i,source,budget,spent,unit=candidates[0]
    cid=f"S{i}"
    text=(f"- Stated budget: {budget:,} {unit} [{cid}]\n"
          f"- Stated actual expenditure: {spent:,} {unit} [{cid}]\n"
          f"- Difference: **{budget-spent:,} {unit}** [{cid}]\n\n"
          "Calculated as budget minus actual expenditure; other commitments are not included.")
    return {"answer":text,"sources":[{**source,"citation":cid}],
            "status":"citations_resolved","method":"deterministic_document_calculation",
            "semantic_verification":False,"verification_method":"decimal_arithmetic"}
